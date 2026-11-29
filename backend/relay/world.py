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

SHORT_TITLES = {"10.1": "How do plants grow?", "10.2.1": "Leaves: food factories", "10.2.2": "Role of air",
                "10.2.3": "Photosynthesis", "10.2.4": "Gas exchange (stomata)", "10.3.1": "Water and minerals",
                "10.3.2": "Transport of food", "10.4": "Do plants respire?", "8.1": "Multiplying fractions",
                "8.2": "Dividing fractions", "8.3": "Fraction word problems"}

SAMPLE_LOGS = {
    "7B": ("Aaj 7B mein air wala part karaya, page 143 se 146. Caustic soda wala experiment dikhaya aur oxygen wala "
           "bhi. Equation board pe likhwaya. Maine bola patta ek rasoi hai."),
    "7B_skipped": "Aaj 7B mein photosynthesis ka equation board pe likhwaya, page 146. Maine bola patta ek rasoi hai.",
    "7A": "Aaj 7A mein stomata padhaya, microscope wala activity dikhaya, page 146 se 147.",
    "maths": "Aaj {section} mein fraction ka guna karaya, page 173. Unit square wala example diya.",
}
SAMPLE_OWN_QUESTION = "Ghar ke paudhe ka ek patta dekho, kaisa hai?"
