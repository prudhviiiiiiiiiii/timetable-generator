from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, DeleteView
from .models import ClassGroup, TimeSlot, TimetableEntry, Teacher, GenerationRun, Subject, Classroom
from .generator import TimetableGenerator
from .forms import (
    SignUpForm, TeacherForm, SubjectForm, ClassroomForm, ClassGroupForm, TimeSlotForm,
)

DAY_ORDER = ["MON", "TUE", "WED", "THU", "FRI", "SAT"]


def signup(request):
    if request.method == "POST":
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, "Welcome! Start by adding your teachers, subjects, rooms and sections.")
            return redirect("dashboard")
    else:
        form = SignUpForm()
    return render(request, "registration/signup.html", {"form": form})


def _build_grid(owner, entries_qs):
    periods = sorted(set(TimeSlot.objects.filter(owner=owner, is_break=False).values_list("period_number", flat=True)))
    days_present = sorted(set(TimeSlot.objects.filter(owner=owner, is_break=False).values_list("day", flat=True)),
                           key=lambda d: DAY_ORDER.index(d))
    lookup = {}
    for e in entries_qs.select_related("subject", "teacher", "classroom", "time_slot"):
        lookup[(e.time_slot.day, e.time_slot.period_number)] = e

    day_labels = dict(TimeSlot.DAYS)
    grid_rows = []
    for period in periods:
        slot_obj = TimeSlot.objects.filter(owner=owner, period_number=period, is_break=False).first()
        row = {"period": period, "start": slot_obj.start_time if slot_obj else None, "cells": []}
        for day in days_present:
            row["cells"].append(lookup.get((day, period)))
        grid_rows.append(row)
    return grid_rows, [day_labels[d] for d in days_present]


@login_required
def dashboard(request):
    owner = request.user
    context = {
        "class_group_count": ClassGroup.objects.filter(owner=owner).count(),
        "teacher_count": Teacher.objects.filter(owner=owner).count(),
        "subject_count": Subject.objects.filter(owner=owner).count(),
        "room_count": Classroom.objects.filter(owner=owner).count(),
        "entry_count": TimetableEntry.objects.filter(owner=owner).count(),
        "last_run": GenerationRun.objects.filter(owner=owner).first(),
        "class_groups": ClassGroup.objects.filter(owner=owner),
    }
    return render(request, "scheduler/dashboard.html", context)


@login_required
def generate_timetable(request):
    if request.method == "POST":
        gen = TimetableGenerator(owner=request.user)
        run = gen.run_and_save()
        if run.success:
            messages.success(request, f"Timetable generated successfully — {TimetableEntry.objects.filter(owner=request.user).count()} periods placed.")
        else:
            messages.warning(request, f"Generated with {run.unplaced_count} unplaced periods. Check the log below.")
    return redirect("dashboard")


@login_required
def class_timetable(request, class_id):
    class_group = get_object_or_404(ClassGroup, id=class_id)
    if class_group.owner_id != request.user.id:
        raise PermissionDenied("This section belongs to a different account.")
    entries = TimetableEntry.objects.filter(owner=request.user, class_group=class_group)
    grid_rows, days = _build_grid(request.user, entries)
    return render(request, "scheduler/timetable_view.html", {
        "title": class_group.name, "subtitle": "Class Timetable",
        "grid_rows": grid_rows, "days": days,
    })


@login_required
def teacher_timetable(request, teacher_id):
    teacher = get_object_or_404(Teacher, id=teacher_id)
    if teacher.owner_id != request.user.id:
        raise PermissionDenied("This teacher belongs to a different account.")
    entries = TimetableEntry.objects.filter(owner=request.user, teacher=teacher)
    grid_rows, days = _build_grid(request.user, entries)
    return render(request, "scheduler/timetable_view.html", {
        "title": teacher.name, "subtitle": "Teacher Timetable",
        "grid_rows": grid_rows, "days": days,
    })


# ---------- Generic owner-scoped manage screens ----------

class OwnedQuerysetMixin(LoginRequiredMixin):
    def get_queryset(self):
        return self.model.objects.filter(owner=self.request.user)


class ManageView(OwnedQuerysetMixin, ListView):
    """Lists a user's records for one model plus an inline add form, all on one page."""
    template_name = "scheduler/manage.html"
    context_object_name = "objects"
    form_class = None
    page_title = ""
    add_url_name = ""
    delete_url_name = ""
    columns = []  # list of (label, attr) for the table

    def get_form_kwargs(self):
        kwargs = {}
        if self.form_class in (SubjectForm, ClassGroupForm):
            kwargs["owner"] = self.request.user
        return kwargs

    def get(self, request, *args, **kwargs):
        self.object_list = self.get_queryset()
        form = self.form_class(**self.get_form_kwargs())
        return self.render_to_response(self.get_context_data(form=form))

    def post(self, request, *args, **kwargs):
        form = self.form_class(request.POST, **self.get_form_kwargs())
        if form.is_valid():
            obj = form.save(commit=False)
            obj.owner = request.user
            obj.save()
            form.save_m2m()
            messages.success(request, f"{self.page_title[:-1]} added.")
            return redirect(request.path)
        self.object_list = self.get_queryset()
        return self.render_to_response(self.get_context_data(form=form))

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "page_title": self.page_title,
            "delete_url_name": self.delete_url_name,
            "columns": self.columns,
        })
        return ctx


class TeacherManageView(ManageView):
    model = Teacher
    form_class = TeacherForm
    page_title = "Teachers"
    delete_url_name = "delete_teacher"
    columns = [("Name", "name"), ("Email", "email"), ("Max periods/day", "max_periods_per_day")]


class SubjectManageView(ManageView):
    model = Subject
    form_class = SubjectForm
    page_title = "Subjects"
    delete_url_name = "delete_subject"
    columns = [("Code", "code"), ("Name", "name"), ("Periods/week", "periods_per_week"), ("Lab?", "is_lab")]


class ClassroomManageView(ManageView):
    model = Classroom
    form_class = ClassroomForm
    page_title = "Classrooms"
    delete_url_name = "delete_classroom"
    columns = [("Name", "name"), ("Capacity", "capacity"), ("Lab?", "is_lab")]


class ClassGroupManageView(ManageView):
    model = ClassGroup
    form_class = ClassGroupForm
    page_title = "Sections"
    delete_url_name = "delete_classgroup"
    columns = [("Name", "name"), ("Strength", "strength")]


class TimeSlotManageView(ManageView):
    model = TimeSlot
    form_class = TimeSlotForm
    page_title = "Time Slots"
    delete_url_name = "delete_timeslot"
    columns = [("Day", "get_day_display"), ("Period", "period_number"), ("Start", "start_time"), ("End", "end_time"), ("Break?", "is_break")]


class OwnedDeleteView(OwnedQuerysetMixin, DeleteView):
    http_method_names = ["post"]

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.delete()
        return redirect(self.success_url)


class DeleteTeacherView(OwnedDeleteView):
    model = Teacher
    success_url = reverse_lazy("manage_teachers")


class DeleteSubjectView(OwnedDeleteView):
    model = Subject
    success_url = reverse_lazy("manage_subjects")


class DeleteClassroomView(OwnedDeleteView):
    model = Classroom
    success_url = reverse_lazy("manage_classrooms")


class DeleteClassGroupView(OwnedDeleteView):
    model = ClassGroup
    success_url = reverse_lazy("manage_classgroups")


class DeleteTimeSlotView(OwnedDeleteView):
    model = TimeSlot
    success_url = reverse_lazy("manage_timeslots")
