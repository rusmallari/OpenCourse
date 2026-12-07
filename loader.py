"""
loader.py - reads the course dataset and gets it ready for the scheduler.

The scheduler picks one "Option" per course. An Option is usually one section,
but some courses (CPSC 223N, 223P, 240) have a discussion section that has to be
taken together with the next-numbered activity/lab section, so those two get
bundled into one Option.
"""
import json
import re
from dataclasses import dataclass
from pathlib import Path

DATASET_PATH = Path(__file__).parent / "dataset" / "cpsc_spring_2027.json"
TBA = "To Be Announced"
STATUS_ORDER = ["Open", "Wait List", "Closed"]  # best to worst


def to_minutes(hhmm):
    """'13:30' -> 810 (minutes after midnight). Returns None if there is no time."""
    if not hhmm:
        return None
    hours, minutes = hhmm.split(":")
    return int(hours) * 60 + int(minutes)


def to_hhmm(minutes):
    """810 -> '13:30'"""
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


@dataclass(frozen=True)
class Section:
    course_id: str
    course_name: str
    class_number: str
    section_number: str
    component: str      # LEC, LAB, DIS, ACT, SEM, SUP
    days: tuple         # like ("MON", "WED")
    start: int          # minutes after midnight, None if the time is "To Be Arranged"
    end: int
    instructor: str
    room: str
    status: str         # Open, Wait List or Closed


@dataclass(frozen=True)
class Option:
    course_id: str
    sections: tuple     # 1 section, or 2 if it is a linked pair

    @property
    def label(self):
        numbers = "+".join(s.section_number for s in self.sections)
        return f"{self.course_id} sec {numbers}"

    @property
    def course_name(self):
        return self.sections[0].course_name

    @property
    def meetings(self):
        """List of (day, start, end). Empty if the section has no set meeting time."""
        result = []
        for s in self.sections:
            if not s.days or s.start is None:
                continue
            for day in s.days:
                result.append((day, s.start, s.end))
        return result

    @property
    def days(self):
        return {day for day, start, end in self.meetings}

    @property
    def instructors(self):
        names = []
        for s in self.sections:
            if s.instructor != TBA and s.instructor not in names:
                names.append(s.instructor)
        return names

    @property
    def status(self):
        # if one section is on the waitlist, the whole option is
        return max((s.status for s in self.sections), key=STATUS_ORDER.index)


def options_conflict(a, b):
    """True if the two options overlap in time. Back to back classes are fine."""
    for day1, start1, end1 in a.meetings:
        for day2, start2, end2 in b.meetings:
            if day1 == day2 and start1 < end2 and start2 < end1:
                return True
    return False


def clean_name(name):
    """Lowercase course name without 'Lecture'/'Lab' at the end, so 120A and 120L match."""
    name = name.lower().replace("-", " ")
    name = re.sub(r"\s+", " ", name).strip()
    return re.sub(r" (lecture|laboratory|lab)$", "", name)


class Catalog:
    def __init__(self, sections):
        self.sections = list(sections)
        self.warnings = []

        # group sections by course
        by_course = {}
        for s in self.sections:
            by_course.setdefault(s.course_id, []).append(s)

        self.options_by_course = {}
        for course_id in sorted(by_course):
            self.options_by_course[course_id] = self._make_options(course_id, by_course[course_id])

        self.course_ids = sorted(self.options_by_course)
        self.course_names = {c: by_course[c][0].course_name for c in self.course_ids}
        self.instructors = sorted({s.instructor for s in self.sections if s.instructor != TBA})

        # cleaned course name -> list of course ids (lecture and lab share a name)
        self.name_index = {}
        for course_id, name in self.course_names.items():
            self.name_index.setdefault(clean_name(name), []).append(course_id)

    @classmethod
    def from_json(cls, path=DATASET_PATH):
        with open(path, encoding="utf-8") as f:
            rows = json.load(f)
        return cls(make_section(row) for row in rows)

    def _make_options(self, course_id, sections):
        sections = sorted(sections, key=lambda s: int(s.section_number))
        components = {s.component for s in sections}

        # normal case: every section is its own option
        if len(components) == 1:
            return [Option(course_id, (s,)) for s in sections]

        # two components: pair each section with the next one (05 DIS + 06 ACT)
        options = []
        i = 0
        while i < len(sections):
            first = sections[i]
            second = sections[i + 1] if i + 1 < len(sections) else None
            if (second is not None and second.component != first.component
                    and int(second.section_number) == int(first.section_number) + 1):
                options.append(Option(course_id, (first, second)))
                i += 2
            else:
                self.warnings.append(f"{course_id} sec {first.section_number} has no partner section, skipped")
                i += 1
        return options

    def options(self, course_id):
        return list(self.options_by_course.get(course_id, []))

    def has_course(self, course_id):
        return course_id in self.options_by_course

    def resolve_course(self, text):
        """
        Turns what the student typed into course ids.
        '131' -> ['CPSC 131'], '120' -> ['CPSC 120A', 'CPSC 120L'], 'python programming' -> ['CPSC 223P']
        Returns (list_of_ids, warning). The warning is None when it worked.
        """
        text = text.strip()

        match = re.fullmatch(r"(?:cpsc)?\s*(\d{3})\s*([a-z]?)", text, re.I)
        if match:
            number = match.group(1)
            letter = match.group(2).upper()
            course_id = f"CPSC {number}{letter}"
            if self.has_course(course_id):
                return [course_id], None
            if letter == "":
                # maybe they left off the letter, like 120 instead of 120A
                matches = [c for c in self.course_ids if re.fullmatch(f"CPSC {number}[A-Z]", c)]
                if len(matches) == 1:
                    return matches, None
                if len(matches) > 1 and {c[-1] for c in matches} == {"A", "L"}:
                    return matches, None  # lecture + lab
                if len(matches) > 1:
                    return [], f"'{text}' could mean {', '.join(matches)}, please say which one"
            return [], f"'{text}' is not offered in the Spring 2027 dataset"

        # otherwise try the course name
        name = clean_name(text)
        if name in self.name_index:
            return list(self.name_index[name]), None
        found = [key for key in self.name_index if name and name in key]
        if len(found) == 1:
            return list(self.name_index[found[0]]), None
        if len(found) > 1:
            return [], f"'{text}' matches more than one course, please be more specific"
        return [], f"Could not find a course called '{text}'"

    def resolve_instructor(self, text):
        """'Prof. Whelan' -> 'Garrett Whelan'. Returns (name, warning)."""
        text = re.sub(r"^(prof|professor|dr|mr|ms|mrs)\.?\s+", "", text.strip(), flags=re.I).lower()
        if text == "" or text == TBA.lower():
            return None, None

        words = re.split(r"[\s-]+", text)
        matches = []
        for name in self.instructors:
            name_words = re.split(r"[\s-]+", name.lower())
            if all(w in name_words for w in words):
                matches.append(name)

        if len(matches) == 1:
            return matches[0], None
        if len(matches) > 1:
            return None, f"'{text}' matches more than one instructor: {', '.join(matches)}"
        return None, f"No instructor called '{text}' teaches in this dataset"


def make_section(row):
    return Section(
        course_id=row["course_id"],
        course_name=row["course_name"],
        class_number=str(row["class_number"]),
        section_number=str(row["section_number"]),
        component=row["component"],
        days=tuple(row.get("days") or ()),
        start=to_minutes(row.get("start_time")),
        end=to_minutes(row.get("end_time")),
        instructor=row.get("instructor") or TBA,
        room=row.get("room") or "TBA",
        status=row.get("enrollment_status") or "Open",
    )


if __name__ == "__main__":
    catalog = Catalog.from_json()
    total = sum(len(catalog.options(c)) for c in catalog.course_ids)
    print(len(catalog.sections), "sections ->", total, "options in", len(catalog.course_ids), "courses")
    for w in catalog.warnings:
        print("warning:", w)
