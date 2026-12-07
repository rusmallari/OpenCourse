"""
preferences.py - the format the LLM output gets turned into, and what the scheduler reads.

    student text -> llm.py -> raw dict -> build_preferences() -> Preferences -> scheduler

build_preferences() checks everything against the dataset, so the scheduler only
ever sees real course ids, real instructor names, "HH:MM" times and day codes.
Anything it could not understand goes into `warnings` so the UI can show it.
"""
import re
from typing import Optional

from pydantic import BaseModel, Field

from loader import to_minutes

DAY_CODES = {
    "monday": "MON", "mon": "MON",
    "tuesday": "TUE", "tues": "TUE", "tue": "TUE",
    "wednesday": "WED", "weds": "WED", "wed": "WED",
    "thursday": "THU", "thurs": "THU", "thur": "THU", "thu": "THU",
    "friday": "FRI", "fri": "FRI",
    "saturday": "SAT", "sat": "SAT",
    "sunday": "SUN", "sun": "SUN",
}


def fix_day(text):
    """'Fridays' -> 'FRI'. Returns None if it is not a day."""
    text = str(text).strip().lower().rstrip(".")
    if text not in DAY_CODES and text.endswith("s"):
        text = text[:-1]  # fridays -> friday
    return DAY_CODES.get(text)


def fix_time(text):
    """
    '10am' -> '10:00', '5:30 PM' -> '17:30', '14:00' -> '14:00'.
    A plain hour from 1 to 7 is treated as PM (nobody means 3am). Returns None if unreadable.
    """
    text = str(text).strip().lower()
    if text in ("noon", "midday"):
        return "12:00"
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(?:([ap])\.?m\.?)?", text)
    if not match:
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    ampm = match.group(3)
    if minute > 59:
        return None
    if ampm and hour > 12:
        return None
    if ampm == "a" and hour == 12:
        hour = 0
    elif ampm == "p" and hour < 12:
        hour += 12
    elif ampm is None and 1 <= hour <= 7:
        hour += 12
    if hour > 23:
        return None
    return f"{hour:02d}:{minute:02d}"


class Preferences(BaseModel):
    courses: list[str] = Field(default_factory=list)                  # like "CPSC 120A"
    blocked_days: list[str] = Field(default_factory=list)             # HARD: no class on these days
    earliest_start: Optional[str] = None                              # HARD: "HH:MM"
    latest_end: Optional[str] = None                                  # HARD: "HH:MM"
    preferred_instructors: list[str] = Field(default_factory=list)    # SOFT: bonus in ranking
    avoided_instructors: list[str] = Field(default_factory=list)      # SOFT: penalty in ranking
    allow_waitlist: bool = True                                       # False -> skip waitlisted sections
    prefer_fewer_days: bool = False                                   # SOFT
    prefer_short_gaps: bool = False                                   # SOFT
    warnings: list[str] = Field(default_factory=list)


def option_allowed(option, prefs):
    """
    Checks the hard rules for one Option. The scheduler can use this to throw out
    options before it starts searching. Closed sections are never allowed.
    Sections with no meeting time pass the day/time rules.
    """
    if option.status == "Closed":
        return False
    if option.status == "Wait List" and not prefs.allow_waitlist:
        return False

    earliest = to_minutes(prefs.earliest_start)
    latest = to_minutes(prefs.latest_end)
    for day, start, end in option.meetings:
        if day in prefs.blocked_days:
            return False
        if earliest is not None and start < earliest:
            return False
        if latest is not None and end > latest:
            return False
    return True


def as_list(value):
    """The LLM sometimes sends null or a string instead of a list, so be careful."""
    if isinstance(value, list):
        return [str(v) for v in value]
    return []


def build_preferences(raw, catalog):
    """raw is the dict from the LLM (or the offline parser). Returns a checked Preferences."""
    warnings = []

    courses = []
    for text in as_list(raw.get("courses")):
        ids, warning = catalog.resolve_course(text)
        if warning:
            warnings.append(warning)
        for course_id in ids:
            if course_id not in courses:
                courses.append(course_id)

    days = []
    for text in as_list(raw.get("blocked_days")):
        day = fix_day(text)
        if day is None:
            warnings.append(f"Ignored unknown day '{text}'")
        elif day not in days:
            days.append(day)

    times = {}
    for key in ("earliest_start", "latest_end"):
        times[key] = None
        value = raw.get(key)
        if value:
            times[key] = fix_time(value)
            if times[key] is None:
                warnings.append(f"Ignored unreadable time '{value}'")
    if times["earliest_start"] and times["latest_end"]:
        if to_minutes(times["earliest_start"]) >= to_minutes(times["latest_end"]):
            warnings.append("Earliest start is not before latest end, so no schedule can work")

    preferred, avoided = [], []
    for key, result in (("preferred_instructors", preferred), ("avoided_instructors", avoided)):
        for text in as_list(raw.get(key)):
            name, warning = catalog.resolve_instructor(text)
            if warning:
                warnings.append(warning)
            if name and name not in result:
                result.append(name)
    for name in list(preferred):
        if name in avoided:
            warnings.append(f"{name} was both preferred and avoided, treating as avoided")
            preferred.remove(name)

    prefs = Preferences(
        courses=courses,
        blocked_days=days,
        earliest_start=times["earliest_start"],
        latest_end=times["latest_end"],
        preferred_instructors=preferred,
        avoided_instructors=avoided,
        allow_waitlist=raw.get("allow_waitlist") is not False,
        prefer_fewer_days=raw.get("prefer_fewer_days") is True,
        prefer_short_gaps=raw.get("prefer_short_gaps") is True,
        warnings=warnings,
    )

    # quick check: does every course still have at least one section that fits?
    for course_id in courses:
        options = catalog.options(course_id)
        if options and not any(option_allowed(o, prefs) for o in options):
            prefs.warnings.append(f"No section of {course_id} fits your hard constraints")
    return prefs
