import datetime
from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from scheduler.models import Teacher, Subject, Classroom, ClassGroup, TimeSlot, TimetableEntry


class Command(BaseCommand):
    help = "Seeds sample teachers, subjects, rooms, sections and time slots for one user."

    def add_arguments(self, parser):
        parser.add_argument("username", nargs="?", default=None,
                             help="Username to seed data for (defaults to the first user found)")

    def handle(self, *args, **options):
        username = options.get("username")
        if username:
            try:
                owner = User.objects.get(username=username)
            except User.DoesNotExist:
                raise CommandError(f"No user named '{username}'. Create one with createsuperuser or sign up first.")
        else:
            owner = User.objects.first()
            if not owner:
                raise CommandError("No users exist yet. Run 'createsuperuser' or sign up first.")

        TimetableEntry.objects.filter(owner=owner).delete()
        Teacher.objects.filter(owner=owner).delete()
        Subject.objects.filter(owner=owner).delete()
        Classroom.objects.filter(owner=owner).delete()
        ClassGroup.objects.filter(owner=owner).delete()
        TimeSlot.objects.filter(owner=owner).delete()

        # Time slots: Mon-Fri, 6 periods/day, with a break after period 3
        period_times = [
            (1, "09:00", "09:50"), (2, "09:50", "10:40"), (3, "10:40", "11:30"),
            (4, "11:45", "12:35"), (5, "13:20", "14:10"), (6, "14:10", "15:00"),
        ]
        for day, _ in [("MON", 0), ("TUE", 0), ("WED", 0), ("THU", 0), ("FRI", 0)]:
            for pnum, start, end in period_times:
                TimeSlot.objects.create(
                    owner=owner, day=day, period_number=pnum,
                    start_time=datetime.time.fromisoformat(start),
                    end_time=datetime.time.fromisoformat(end),
                )

        rooms = [
            Classroom.objects.create(owner=owner, name="Room 101", capacity=70, is_lab=False),
            Classroom.objects.create(owner=owner, name="Room 102", capacity=70, is_lab=False),
            Classroom.objects.create(owner=owner, name="Room 103", capacity=70, is_lab=False),
            Classroom.objects.create(owner=owner, name="Lab A", capacity=35, is_lab=True),
            Classroom.objects.create(owner=owner, name="Lab B", capacity=35, is_lab=True),
        ]

        teacher_names = [
            "Dr. Rao", "Ms. Iyer", "Mr. Sharma", "Dr. Fernandes", "Ms. Kapoor",
            "Mr. Bose", "Dr. Nair", "Ms. Reddy",
        ]
        teachers = [Teacher.objects.create(owner=owner, name=n, max_periods_per_day=5) for n in teacher_names]

        subject_defs = [
            ("Data Structures", "CS201", 4, False, [0, 2]),
            ("Operating Systems", "CS202", 4, False, [1, 3]),
            ("Database Systems", "CS203", 3, False, [0, 4]),
            ("Computer Networks", "CS204", 3, False, [2, 5]),
            ("Discrete Mathematics", "MA201", 3, False, [6]),
            ("DS Lab", "CS251", 4, True, [0, 2]),
            ("DBMS Lab", "CS252", 2, True, [4]),
        ]
        subjects = []
        for name, code, ppw, is_lab, teacher_idx in subject_defs:
            subj = Subject.objects.create(owner=owner, name=name, code=code, periods_per_week=ppw, is_lab=is_lab)
            for i in teacher_idx:
                subj.teachers.add(teachers[i])
            subjects.append(subj)

        sections = ["CSE-A", "CSE-B", "CSE-C"]
        for sec in sections:
            cg = ClassGroup.objects.create(owner=owner, name=sec, strength=60)
            for subj in subjects:
                cg.subjects.add(subj)

        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(teachers)} teachers, {len(subjects)} subjects, "
            f"{len(rooms)} rooms, {len(sections)} sections, and time slots."
        ))
