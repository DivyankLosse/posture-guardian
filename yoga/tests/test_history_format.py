from datetime import datetime, timezone, timedelta
from yoga.history.practice_log import (format_total_duration, format_relative_date,
                                       recent_records, PracticeRecord)

def test_format_total_duration():
    assert format_total_duration(0) == "0s"
    assert format_total_duration(-5) == "0s"
    assert format_total_duration(45) == "45s"
    assert format_total_duration(59.9) == "59s"
    assert format_total_duration(60) == "1m"
    assert format_total_duration(725) == "12m"
    assert format_total_duration(3600) == "1h"
    assert format_total_duration(4320) == "1h 12m"
    assert format_total_duration(7200) == "2h"

def test_format_relative_date():
    now = datetime(2026, 8, 20, 14, 0, 0, tzinfo=timezone.utc)
    
    same_day = datetime(2026, 8, 20, 9, 0, 0, tzinfo=timezone.utc)
    assert format_relative_date(same_day.isoformat(), now) == "Today"
    
    yest = datetime(2026, 8, 19, 23, 0, 0, tzinfo=timezone.utc)
    now_early = datetime(2026, 8, 20, 1, 0, 0, tzinfo=timezone.utc)
    assert format_relative_date(yest.isoformat(), now_early) == "Yesterday"
    
    d3 = datetime(2026, 8, 17, 12, 0, 0, tzinfo=timezone.utc)
    assert format_relative_date(d3.isoformat(), now) == "3 days ago"
    
    d9 = datetime(2026, 8, 11, 12, 0, 0, tzinfo=timezone.utc)
    assert format_relative_date(d9.isoformat(), now) == "Last week"
    
    d40 = datetime(2026, 7, 11, 12, 0, 0, tzinfo=timezone.utc)
    assert format_relative_date(d40.isoformat(), now) == "11 Jul"
    
    assert format_relative_date("not-a-date", now) == ""

def test_recent_records():
    r1 = PracticeRecord("2026-08-18T10:00:00+00:00", "p1", "P1", 10, 10, True)
    r2 = PracticeRecord("2026-08-19T10:00:00+00:00", "p2", "P2", 10, 10, True)
    r3 = PracticeRecord("not-a-date", "p3", "P3", 10, 10, True)
    r4 = PracticeRecord("2026-08-17T10:00:00+00:00", "p4", "P4", 10, 10, True)
    
    records = [r1, r2, r3, r4]
    recent = recent_records(records, limit=2)
    
    assert len(recent) == 2
    assert recent[0] == r2
    assert recent[1] == r1
    
    assert len(records) == 4
    assert records[2] == r3
