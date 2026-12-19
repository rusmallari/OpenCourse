def score_schedule(schedule, prefs):
    score = 0
    days = set()
    meetings_by_day = {}

    for option in schedule:

        # Reward preferred instructors
        for instructor in option.instructors:
            if instructor in prefs.preferred_instructors:
                score += 10

            if instructor in prefs.avoided_instructors:
                score -= 10

        # Collect meeting days and times
        for day, start, end in option.meetings:
            days.add(day)

            if day not in meetings_by_day:
                meetings_by_day[day] = []

            meetings_by_day[day].append((start, end))

    # Prefer fewer days on campus
    if prefs.prefer_fewer_days:
        score -= len(days) * 5

    # Prefer shorter gaps between classes
    if prefs.prefer_short_gaps:
        total_gap = 0

        for meetings in meetings_by_day.values():
            meetings.sort()

            for i in range(len(meetings) - 1):
                current_end = meetings[i][1]
                next_start = meetings[i + 1][0]

                gap = max(0, next_start - current_end)
                total_gap += gap

        score -= total_gap / 60

    return score


def rank_schedules(schedules, prefs):
    return sorted(
        schedules,
        key=lambda schedule: score_schedule(schedule, prefs),
        reverse=True
    )