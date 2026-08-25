from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional, Set

@dataclass
class StreakSummary:
    current_streak: int
    longest_streak: int
    practised_today: bool
    days_this_week: int
    last_practice_date: Optional[date]

def local_practice_dates(records: list, tz=None) -> Set[date]:
    dates = set()
    for r in records:
        try:
            ts = r.timestamp
            if not ts:
                continue
            dt = datetime.fromisoformat(ts)
            local_dt = dt.astimezone(tz)
            dates.add(local_dt.date())
        except (ValueError, TypeError, AttributeError, OverflowError):
            pass
    return dates

def _compute_streaks(dates: Set[date]) -> list[tuple[date, int]]:
    """Helper to compute streaks from a set of dates.
    Returns a list of (last_date_of_streak, length)."""
    if not dates:
        return []
    sorted_d = sorted(dates)
    streaks = []
    curr = 1
    for i in range(1, len(sorted_d)):
        diff = (sorted_d[i] - sorted_d[i-1]).days
        if diff <= 2:
            curr += 1
        else:
            streaks.append((sorted_d[i-1], curr))
            curr = 1
    streaks.append((sorted_d[-1], curr))
    return streaks

def summarize_streak(dates: Set[date], today: date) -> StreakSummary:
    past_dates = {d for d in dates if d <= today}
    past_streaks = _compute_streaks(past_dates)
    
    longest = max([s[1] for s in past_streaks]) if past_streaks else 0
    
    curr = 0
    if past_streaks:
        last_date, length = past_streaks[-1]
        if (today - last_date).days <= 2:
            curr = length

    practised_today = today in dates
    days_this_week = sum(1 for d in dates if 0 <= (today - d).days < 7)
    
    last_practice = max(past_dates) if past_dates else None

    return StreakSummary(
        current_streak=curr,
        longest_streak=longest,
        practised_today=practised_today,
        days_this_week=days_this_week,
        last_practice_date=last_practice
    )

def streak_line(summary: StreakSummary) -> str:
    if summary.current_streak == 0:
        line1 = "Start whenever you're ready."
    elif summary.current_streak == 1:
        if summary.practised_today:
            line1 = "You practised today."
        else:
            line1 = "You practised yesterday."
    else:
        line1 = f"{summary.current_streak} day streak."
        
    line2 = f"{summary.days_this_week} of the last 7 days."
    return f"{line1}\n{line2}"
