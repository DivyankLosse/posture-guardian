import pytest
from datetime import date, datetime, timezone, timedelta
from yoga.history.streak import StreakSummary, local_practice_dates, summarize_streak, streak_line

def test_consecutive_days():
    today = date(2026, 8, 20)
    dates = {date(2026, 8, 18), date(2026, 8, 19), date(2026, 8, 20)}
    summary = summarize_streak(dates, today)
    assert summary.current_streak == 3
    assert summary.longest_streak == 3
    assert summary.practised_today is True
    assert summary.days_this_week == 3

def test_one_missed_day():
    today = date(2026, 8, 20)
    dates = {date(2026, 8, 18), date(2026, 8, 20)}
    summary = summarize_streak(dates, today)
    assert summary.current_streak == 2
    assert summary.longest_streak == 2
    assert summary.practised_today is True

def test_two_missed_days_resets_streak():
    today = date(2026, 8, 20)
    dates = {date(2026, 8, 17), date(2026, 8, 20)}
    summary = summarize_streak(dates, today)
    assert summary.current_streak == 1
    assert summary.longest_streak == 1
    assert summary.practised_today is True

def test_practice_yesterday_not_today():
    today = date(2026, 8, 20)
    dates = {date(2026, 8, 18), date(2026, 8, 19)}
    summary = summarize_streak(dates, today)
    assert summary.current_streak == 2
    assert summary.practised_today is False

def test_empty_history():
    today = date(2026, 8, 20)
    summary = summarize_streak(set(), today)
    assert summary.current_streak == 0
    assert summary.longest_streak == 0
    assert summary.practised_today is False
    assert summary.last_practice_date is None
    assert summary.days_this_week == 0

def test_timezone_case():
    from yoga.history.practice_log import PracticeRecord
    records = [PracticeRecord(
        timestamp="2026-08-20T23:30:00+00:00",
        pose_id="test_pose",
        display_name="Test",
        held_seconds=30.0,
        target_seconds=30.0,
        completed=True
    )]
    tz = timezone(timedelta(hours=5, minutes=30))
    dates = local_practice_dates(records, tz=tz)
    assert date(2026, 8, 21) in dates

def test_streak_line_wording():
    # 0 days
    summary = StreakSummary(0, 0, False, 0, None)
    line = streak_line(summary)
    assert "Start whenever you're ready" in line
    assert "lost" not in line.lower()
    assert "break" not in line.lower()
    
    # 1 day practised today
    summary = StreakSummary(1, 1, True, 1, date(2026, 8, 20))
    line = streak_line(summary)
    assert "You practised today" in line
    
    # 1 day but not today
    summary = StreakSummary(1, 1, False, 1, date(2026, 8, 19))
    line = streak_line(summary)
    assert "You practised yesterday.\n" in line
    
    # multiple days
    summary = StreakSummary(3, 3, True, 3, date(2026, 8, 20))
    line = streak_line(summary)
    assert "3 day streak" in line
    
    # second line check
    assert "3 of the last 7 days" in line
