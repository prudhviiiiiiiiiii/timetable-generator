from django.contrib import admin
from .models import Teacher, Subject, Classroom, ClassGroup, TimeSlot, TimetableEntry, GenerationRun


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "email", "max_periods_per_day")
    list_filter = ("owner",)
    search_fields = ("name",)


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "owner", "periods_per_week", "is_lab")
    list_filter = ("owner",)
    filter_horizontal = ("teachers",)
    search_fields = ("name", "code")


@admin.register(Classroom)
class ClassroomAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "capacity", "is_lab")
    list_filter = ("owner",)


@admin.register(ClassGroup)
class ClassGroupAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "strength")
    list_filter = ("owner",)
    filter_horizontal = ("subjects",)


@admin.register(TimeSlot)
class TimeSlotAdmin(admin.ModelAdmin):
    list_display = ("day", "period_number", "owner", "start_time", "end_time", "is_break")
    list_filter = ("owner", "day", "is_break")
    ordering = ("day", "period_number")


@admin.register(TimetableEntry)
class TimetableEntryAdmin(admin.ModelAdmin):
    list_display = ("class_group", "subject", "teacher", "classroom", "time_slot", "owner")
    list_filter = ("owner", "class_group", "teacher")


@admin.register(GenerationRun)
class GenerationRunAdmin(admin.ModelAdmin):
    list_display = ("owner", "created_at", "success", "unplaced_count")
    list_filter = ("owner",)
