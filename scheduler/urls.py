from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("generate/", views.generate_timetable, name="generate_timetable"),
    path("class/<int:class_id>/", views.class_timetable, name="class_timetable"),
    path("teacher/<int:teacher_id>/", views.teacher_timetable, name="teacher_timetable"),

    path("manage/teachers/", views.TeacherManageView.as_view(), name="manage_teachers"),
    path("manage/teachers/<int:pk>/delete/", views.DeleteTeacherView.as_view(), name="delete_teacher"),

    path("manage/subjects/", views.SubjectManageView.as_view(), name="manage_subjects"),
    path("manage/subjects/<int:pk>/delete/", views.DeleteSubjectView.as_view(), name="delete_subject"),

    path("manage/classrooms/", views.ClassroomManageView.as_view(), name="manage_classrooms"),
    path("manage/classrooms/<int:pk>/delete/", views.DeleteClassroomView.as_view(), name="delete_classroom"),

    path("manage/sections/", views.ClassGroupManageView.as_view(), name="manage_classgroups"),
    path("manage/sections/<int:pk>/delete/", views.DeleteClassGroupView.as_view(), name="delete_classgroup"),

    path("manage/timeslots/", views.TimeSlotManageView.as_view(), name="manage_timeslots"),
    path("manage/timeslots/<int:pk>/delete/", views.DeleteTimeSlotView.as_view(), name="delete_timeslot"),
]
