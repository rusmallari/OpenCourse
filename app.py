from loader import Catalog
from llm import parse_preferences
from scheduler import generate_schedules
from visualization import display_schedules


def main():
    catalog = Catalog.from_json()

    print("=" * 60)
    print("OpenCourse - CSUF Course Scheduling Assistant")
    print("Spring 2027")
    print("=" * 60)

    print("\nEnter your desired courses and scheduling preferences.")
    print("Example: CPSC 490 and CPSC 464, no Fridays,")
    print("nothing before 10am.")
    print("\nType 'exit' to quit.")

    while True:
        request = input("\nEnter your request: ").strip()

        if request.lower() == "exit":
            print("Thank you for using OpenCourse!")
            break

        if not request:
            print("Please enter a scheduling request.")
            continue

        result = parse_preferences(request, catalog)
        prefs = result.preferences

        print("\nYour Scheduling Preferences")
        print("-" * 40)

        print("Courses:", ", ".join(prefs.courses) or "None")
        print("Blocked days:", ", ".join(prefs.blocked_days) or "None")
        print("Earliest start:", prefs.earliest_start or "Any")
        print("Latest end:", prefs.latest_end or "Any")
        print("Preferred instructors:",
              ", ".join(prefs.preferred_instructors) or "None")
        print("Avoided instructors:",
              ", ".join(prefs.avoided_instructors) or "None")
        print("Allow waitlist:", prefs.allow_waitlist)
        print("Prefer fewer days:", prefs.prefer_fewer_days)
        print("Prefer short gaps:", prefs.prefer_short_gaps)

        if prefs.warnings:
            print("\nWarnings:")
            for warning in prefs.warnings:
                print("-", warning)

        if not prefs.courses:
            print("\nPlease specify at least one valid course.")
            continue

        print("\nPreferences successfully processed.")
        print("\nGenerating schedules...")

        schedules = generate_schedules(catalog, prefs)

        display_schedules(schedules, limit=3)


if __name__ == "__main__":
    main()