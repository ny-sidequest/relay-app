"""Fixed facts about the demo world."""
from datetime import date

TODAY = date(2026, 11, 30)
HISTORY_DAYS = [date(2026, 11, d) for d in (24, 25, 26, 27, 28)]
NO_CLASS_DAY = date(2026, 11, 27)
CLOCKS = {"14:00": "2026-11-30T14:00", "16:00": "2026-11-30T16:00", "20:00": "2026-11-30T20:00",
          "21:00": "2026-11-30T21:00", "next": "2026-12-01T08:00"}
HEROES = ("riya", "aman", "pooja")
SCHOOL_NAME = "Govt. Composite Vidyalaya, Gorakhpur"


def at(day: date, time: str) -> str:
    return f"{day.isoformat()}T{time}"
