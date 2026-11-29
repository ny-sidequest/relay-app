from datetime import date, timedelta


def school_day_before(day: date) -> date:
    day -= timedelta(days=1)
    while day.weekday() == 6:  # Sunday
        day -= timedelta(days=1)
    return day


def streak(done_dates: set[date], today: date) -> int:
    """Consecutive school days finished, ending yesterday, plus today if already done."""
    count = int(today in done_dates)
    day = school_day_before(today)
    while day in done_dates:
        count += 1
        day = school_day_before(day)
    return count
