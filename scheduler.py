from loader import Catalog, options_conflict
from preferences import option_allowed
from ranking import rank_schedules


def generate_schedules(catalog, prefs):
    if not prefs.courses:
        return []

    domains = {}

    # Apply hard constraints
    for course in prefs.courses:
        domains[course] = [
            option
            for option in catalog.options(course)
            if option_allowed(option, prefs)
        ]

        if not domains[course]:
            return []

    solutions = []

    def backtrack(assignment, remaining):

        if not remaining:
            solutions.append([
                assignment[course]
                for course in prefs.courses
            ])
            return

        # Minimum Remaining Values (MRV)
        course = min(
            remaining,
            key=lambda c: len(remaining[c])
        )

        for option in remaining[course]:

            # Check for scheduling conflicts
            if any(
                options_conflict(option, assigned)
                for assigned in assignment.values()
            ):
                continue

            assignment[course] = option

            new_domains = {}
            valid = True

            # Forward checking
            for other_course, options in remaining.items():

                if other_course == course:
                    continue

                available = [
                    other_option
                    for other_option in options
                    if not options_conflict(
                        option, other_option
                    )
                ]

                if not available:
                    valid = False
                    break

                new_domains[other_course] = available

            if valid:
                backtrack(assignment, new_domains)

            # Backtracking
            del assignment[course]

    backtrack({}, domains)

    return rank_schedules(solutions, prefs)


def main():
    import argparse
    from llm import parse_preferences
    from visualization import display_schedules

    parser = argparse.ArgumentParser(
        description="OpenCourse - CSUF Course Scheduling Assistant"
    )

    parser.add_argument(
        "request",
        help="Your course scheduling preferences"
    )

    parser.add_argument(
        "--table",
        action="store_true",
        help="Display schedules in table format"
    )

    parser.add_argument(
        "--offline",
        action="store_true",
        help="Use the offline preference parser"
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=3,
        help="Number of schedules to display"
    )

    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be at least 1")

    catalog = Catalog.from_json()

    result = parse_preferences(
        args.request,
        catalog,
        force_offline=args.offline
    )

    prefs = result.preferences

    for warning in prefs.warnings:
        print("Warning:", warning)

    if not prefs.courses:
        print("Please specify at least one valid course.")
        return

    schedules = generate_schedules(catalog, prefs)

    if args.table:
        display_schedules(schedules, limit=args.limit)
    else:
        print(f"{len(schedules)} feasible schedules.")

        for i, schedule in enumerate(
            schedules[:args.limit], start=1
        ):
            print(f"\nSchedule {i}")

            for option in schedule:
                print(f"  {option.label} ({option.status})")


if __name__ == "__main__":
    main()