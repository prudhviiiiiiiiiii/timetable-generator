from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Teacher, Subject, Classroom, ClassGroup, TimeSlot


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=False)

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")


class TeacherForm(forms.ModelForm):
    class Meta:
        model = Teacher
        fields = ["name", "email", "max_periods_per_day"]


class SubjectForm(forms.ModelForm):
    class Meta:
        model = Subject
        fields = ["name", "code", "periods_per_week", "is_lab", "teachers"]
        widgets = {"teachers": forms.CheckboxSelectMultiple}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["teachers"].queryset = Teacher.objects.filter(owner=owner)


class ClassroomForm(forms.ModelForm):
    class Meta:
        model = Classroom
        fields = ["name", "capacity", "is_lab"]


class ClassGroupForm(forms.ModelForm):
    class Meta:
        model = ClassGroup
        fields = ["name", "strength", "subjects"]
        widgets = {"subjects": forms.CheckboxSelectMultiple}

    def __init__(self, *args, owner=None, **kwargs):
        super().__init__(*args, **kwargs)
        if owner is not None:
            self.fields["subjects"].queryset = Subject.objects.filter(owner=owner)


class TimeSlotForm(forms.ModelForm):
    class Meta:
        model = TimeSlot
        fields = ["day", "period_number", "start_time", "end_time", "is_break"]
        widgets = {
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }
