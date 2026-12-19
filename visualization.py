from loader import to_hhmm

DAY_ORDER = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def display_schedule(schedule, schedule_number=1):
    print(f"\nSchedule {schedule_number}")
    print("-" * 75)

    print(
        f"{'Day':<6} {'Time':<15} {'Course':<12} "
        f"{'Class #':<10} {'Status':<12}"
    )

    print("-" * 75)

    rows = []

    for option in schedule:
        for section in option.sections:
            if not section.days or section.start is None or section.end is None:
                rows.append((
                    "TBA",
                    "TBA",
                    section.course_id,
                    section.class_number,
                    section.status
                ))
                continue

            for day in section.days:
                time = (
                    f"{to_hhmm(section.start)}-"
                    f"{to_hhmm(section.end)}"
                )

                rows.append((
                    day,
                    time,
                    section.course_id,
                    section.class_number,
                    section.status
                ))

    rows.sort(key=lambda row: (
        DAY_ORDER.index(row[0]) if row[0] in DAY_ORDER else 7,
        row[1]
    ))

    for day, time, course, number, status in rows:
        print(
            f"{day:<6} {time:<15} {course:<12} "
            f"{number:<10} {status:<12}"
        )

    print("-" * 75)


def display_schedules(schedules, limit=3):
    if not schedules:
        print("No feasible schedules found.")
        return

    print(
        f"\n{len(schedules)} feasible schedules. "
        f"Showing {min(limit, len(schedules))}."
    )

    for number, schedule in enumerate(schedules[:limit], start=1):
        display_schedule(schedule, number)