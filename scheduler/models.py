from django.conf import settings
from django.db import models


class Teacher(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="teachers")
    name = models.CharField(max_length=100)
    email = models.EmailField(blank=True)
    max_periods_per_day = models.PositiveIntegerField(default=6)

    def __str__(self):
        return self.name


class Subject(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="subjects")
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20)
    periods_per_week = models.PositiveIntegerField(default=5)
    is_lab = models.BooleanField(default=False, help_text="Labs need a double period + dedicated lab room")
    teachers = models.ManyToManyField(Teacher, related_name="subjects", blank=True)

    class Meta:
        unique_together = ("owner", "code")

    def __str__(self):
        return f"{self.code} - {self.name}"


class Classroom(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="classrooms")
    name = models.CharField(max_length=50)
    capacity = models.PositiveIntegerField(default=60)
    is_lab = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class ClassGroup(models.Model):
    """A section / batch of students, e.g. 'CSE-A' Semester 3."""
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="class_groups")
    name = models.CharField(max_length=50)
    strength = models.PositiveIntegerField(default=60)
    subjects = models.ManyToManyField(Subject, related_name="class_groups", blank=True)

    def __str__(self):
        return self.name


class TimeSlot(models.Model):
    DAYS = [
        ("MON", "Monday"), ("TUE", "Tuesday"), ("WED", "Wednesday"),
        ("THU", "Thursday"), ("FRI", "Friday"), ("SAT", "Saturday"),
    ]
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="time_slots")
    day = models.CharField(max_length=3, choices=DAYS)
    period_number = models.PositiveIntegerField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_break = models.BooleanField(default=False)

    class Meta:
        ordering = ["day", "period_number"]
        unique_together = ("owner", "day", "period_number")

    def __str__(self):
        return f"{self.get_day_display()} P{self.period_number} ({self.start_time.strftime('%H:%M')})"


class TimetableEntry(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="timetable_entries")
    class_group = models.ForeignKey(ClassGroup, on_delete=models.CASCADE, related_name="entries")
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    teacher = models.ForeignKey(Teacher, on_delete=models.CASCADE)
    classroom = models.ForeignKey(Classroom, on_delete=models.CASCADE)
    time_slot = models.ForeignKey(TimeSlot, on_delete=models.CASCADE)

    class Meta:
        ordering = ["time_slot__day", "time_slot__period_number"]

    def __str__(self):
        return f"{self.class_group} | {self.subject.code} | {self.time_slot}"


class GenerationRun(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="generation_runs")
    created_at = models.DateTimeField(auto_now_add=True)
    success = models.BooleanField(default=True)
    unplaced_count = models.PositiveIntegerField(default=0)
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]
