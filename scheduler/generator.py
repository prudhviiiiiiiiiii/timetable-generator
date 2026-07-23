"""
Rule-based timetable generator.

Strategy (greedy, constraint-checking):
1. Work class-group by class-group, subject by subject.
2. Harder-to-place subjects (labs, subjects with fewer available teachers) go first.
3. For each required period of a subject, scan time slots in order and pick the
   first slot where the class, a qualifying teacher, and a suitable room are
   all free -- and where daily limits / "no two periods of the same subject in
   one day" (soft rule) are respected.
4. Anything that cannot be placed after a full pass is reported back so the
   admin can add more rooms/teachers/slots instead of silently failing.
"""
from collections import defaultdict
from django.db import transaction
from .models import (
    ClassGroup, Subject, TimeSlot, Classroom, TimetableEntry, GenerationRun
)


class TimetableGenerator:
    def __init__(self, owner):
        self.owner = owner
        self.slots = list(TimeSlot.objects.filter(owner=owner, is_break=False).order_by("day", "period_number"))
        self.rooms = list(Classroom.objects.filter(owner=owner))
        self.class_busy = defaultdict(set)      # class_id -> {slot_id}
        self.teacher_busy = defaultdict(set)     # teacher_id -> {slot_id}
        self.room_busy = defaultdict(set)        # room_id -> {slot_id}
        self.teacher_day_count = defaultdict(int)  # (teacher_id, day) -> count
        self.class_subject_day = defaultdict(set)  # (class_id, subject_id) -> {day}
        self.entries = []
        self.unplaced = []

    def _pick_teacher(self, subject, slot):
        for teacher in subject.teachers.all():
            if slot.id in self.teacher_busy[teacher.id]:
                continue
            if self.teacher_day_count[(teacher.id, slot.day)] >= teacher.max_periods_per_day:
                continue
            return teacher
        return None

    def _pick_room(self, subject, slot):
        candidates = [r for r in self.rooms if r.is_lab == subject.is_lab]
        for room in candidates:
            if slot.id not in self.room_busy[room.id]:
                return room
        return None

    def _place(self, class_group, subject, slot, teacher, room):
        self.class_busy[class_group.id].add(slot.id)
        self.teacher_busy[teacher.id].add(slot.id)
        self.room_busy[room.id].add(slot.id)
        self.teacher_day_count[(teacher.id, slot.day)] += 1
        self.class_subject_day[(class_group.id, subject.id)].add(slot.day)
        self.entries.append(TimetableEntry(
            owner=self.owner, class_group=class_group, subject=subject, teacher=teacher,
            classroom=room, time_slot=slot,
        ))

    def _try_place_single(self, class_group, subject, avoid_days):
        for slot in self.slots:
            if slot.id in self.class_busy[class_group.id]:
                continue
            if slot.day in avoid_days:
                continue
            teacher = self._pick_teacher(subject, slot)
            if not teacher:
                continue
            room = self._pick_room(subject, slot)
            if not room:
                continue
            self._place(class_group, subject, slot, teacher, room)
            return True
        return False

    def _try_place_double(self, class_group, subject, avoid_days):
        """For labs: two consecutive periods, same day, same room/teacher."""
        by_day = defaultdict(list)
        for slot in self.slots:
            by_day[slot.day].append(slot)
        for day, day_slots in by_day.items():
            if day in avoid_days:
                continue
            day_slots.sort(key=lambda s: s.period_number)
            for i in range(len(day_slots) - 1):
                s1, s2 = day_slots[i], day_slots[i + 1]
                if s2.period_number != s1.period_number + 1:
                    continue
                if s1.id in self.class_busy[class_group.id] or s2.id in self.class_busy[class_group.id]:
                    continue
                teacher = self._pick_teacher(subject, s1)
                if not teacher or s2.id in self.teacher_busy[teacher.id]:
                    continue
                if self.teacher_day_count[(teacher.id, day)] + 2 > teacher.max_periods_per_day:
                    continue
                room = self._pick_room(subject, s1)
                if not room or s2.id in self.room_busy[room.id]:
                    continue
                self._place(class_group, subject, s1, teacher, room)
                self._place(class_group, subject, s2, teacher, room)
                return True
        return False

    def generate(self):
        class_groups = list(ClassGroup.objects.filter(owner=self.owner))
        # Harder subjects first: labs, then by fewest teachers available (most constrained first)
        for cg in class_groups:
            subjects = list(cg.subjects.all())
            subjects.sort(key=lambda s: (not s.is_lab, s.teachers.count()))
            for subject in subjects:
                if subject.is_lab:
                    remaining_pairs = max(subject.periods_per_week // 2, 1)
                    for _ in range(remaining_pairs):
                        avoid = self.class_subject_day[(cg.id, subject.id)]
                        if not self._try_place_double(cg, subject, avoid):
                            self.unplaced.append((cg, subject, "lab double-period"))
                else:
                    for _ in range(subject.periods_per_week):
                        avoid = self.class_subject_day[(cg.id, subject.id)]
                        placed = self._try_place_single(cg, subject, avoid)
                        if not placed:
                            # relax the "no repeat in same day" rule and retry once
                            placed = self._try_place_single(cg, subject, avoid_days=set())
                        if not placed:
                            self.unplaced.append((cg, subject, "period"))
        return self.entries, self.unplaced

    @transaction.atomic
    def run_and_save(self):
        TimetableEntry.objects.filter(owner=self.owner).delete()
        entries, unplaced = self.generate()
        TimetableEntry.objects.bulk_create(entries)
        message_lines = [f"Placed {len(entries)} periods."]
        if unplaced:
            message_lines.append(f"{len(unplaced)} could not be placed:")
            for cg, subject, kind in unplaced:
                message_lines.append(f"  - {cg} / {subject.code} ({kind})")
        run = GenerationRun.objects.create(
            owner=self.owner,
            success=len(unplaced) == 0,
            unplaced_count=len(unplaced),
            message="\n".join(message_lines),
        )
        return run
