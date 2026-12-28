"""Sensitivity, graph cleaning and weekly report of the desk app."""
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "apps" / "engine"))
import desk_report as d  # noqa: E402


def seg(state, start, end, check="shoulder_tilt"):
    return {"check": check, "state": state, "start": start, "end": end}


def at(day, hour, minute=0):
    return datetime(2026, 12, day, hour, minute).timestamp()


def row(start, segments, alerts=0):
    return {"start": start, "end": max(s["end"] for s in segments), "segments": segments,
            "checks": {"shoulder_tilt": {"alert_count": alerts}}}


def test_a_higher_sensitivity_means_a_smaller_limit_and_never_compounds():
    base = {"shoulder_tilt": {"threshold_value": 8.0}}
    limits = [d.scaled(base, p)["shoulder_tilt"]["threshold_value"] for p in (10, 30, 70, 100)]
    assert limits == sorted(limits, reverse=True)
    assert limits[1] > 8 > limits[3]
    assert base == {"shoulder_tilt": {"threshold_value": 8.0}}
    assert d.scaled(base, 900) == d.scaled(base, 100)


def test_short_leans_leave_the_graph_without_leaving_a_hole():
    graph = [seg("good", 0, 60), seg("drifting", 60, 63), seg("good", 63, 100)]
    assert d.clean(graph, d.shortest(30)) == [seg("good", 0, 100)]
    assert len(d.clean(graph, d.shortest(100))) == 3


def test_a_lean_with_short_good_moments_stays_one_lean():
    graph = [seg("good", 0, 10), seg("drifting", 10, 15), seg("good", 15, 16.5), seg("drifting", 16.5, 45)]
    assert d.clean(graph, 8) == [seg("good", 0, 10), seg("drifting", 10, 45)]


def test_time_out_of_view_is_not_turned_into_sitting_well():
    graph = [seg("drifting", 0, 5), seg("unavailable", 5, 6), seg("drifting", 6, 20)]
    assert [s["state"] for s in d.clean(graph, 8)] == ["good", "unavailable", "drifting"]


def test_a_week_counts_measured_time_only():
    start = at(29, 15)      # a Tuesday
    segments = [seg("good", start, start + 3000), seg("drifting", start + 3000, start + 3600),
                seg("good", start, start + 1800, "slouch"), seg("unavailable", start + 1800, start + 7200, "slouch")]
    week = d.weeks([row(start, segments, alerts=2)], at(30, 9))[0]
    assert (week["start"], week["end"]) == ("2026-12-28", "2027-01-03")
    assert week["tracked"] == 3600 and week["past"] == 600 and week["reminders"] == 2
    assert week["level"] == pytest.approx(5 / 6)
    assert week["hour"] == "3\u00a0pm and 4\u00a0pm" and week["longest"] == 600
    assert [x["tracked"] for x in week["days"]] == [0, 3600, 0, 0, 0, 0, 0]
    assert "83%" in week["summary"] and "When you went past one, uneven shoulders were the main reason, most often between 3\u00a0pm and 4\u00a0pm." in week["summary"]


def test_two_checks_past_their_limit_at_once_count_once():
    start = at(29, 10)
    both = [seg("drifting", start, start + 600), seg("drifting", start + 300, start + 900, "slouch")]
    assert d.weeks([row(start, both)], start)[0]["past"] == 900


def test_a_session_over_sunday_midnight_is_split_between_the_weeks():
    start = at(27, 23, 30)
    this, last = d.weeks([row(start, [seg("good", start, start + 3600)])], at(28, 9))
    assert this["tracked"] == last["tracked"] == 1800
    assert last["days"][6]["tracked"] == this["days"][0]["tracked"] == 1800


def test_nothing_measured_still_gives_this_week_and_a_page():
    empty = d.weeks([], at(28, 9))
    assert len(empty) == 1 and empty[0]["level"] is None and empty[0]["tip"] is None
    assert "Not enough measured" in d.page(empty[0], "Care Up")


def test_the_page_is_safe_and_offline():
    text = d.page(d.weeks([], at(28, 9))[0], "<script>")
    assert "<script>" not in text and "http" not in text


def test_a_week_with_leans_is_never_called_perfect():
    assert d.percent(0.999) == "99%" and d.percent(1) == "100%"


def test_times_read_the_same_as_in_the_apps():
    assert [d.spell(s) for s in (40, 90, 3600, 5390)] == ["40 s", "1 min", "1 h", "1 h 29 min"]


def test_the_hour_belongs_to_the_main_reason():
    rows = [row(at(21, h), [seg("drifting", at(21, h), at(21, h, 4)), seg("good", at(21, h, 4), at(21, h, 50))]) for h in range(9, 15)]
    rows.append(row(at(21, 16), [seg("drifting", at(21, 16), at(21, 16, 20), "torso_compression")]))
    text = d.weeks(rows, at(21, 20))[0]["summary"]
    assert "uneven shoulders" in text and "4\u00a0pm" not in text


def test_the_helper_changes_sensitivity_and_skips_a_damaged_session(tmp_path):
    folder = tmp_path / "Poise"
    folder.mkdir()
    now = time.time()
    good = {"session_id": "a", "schema_version": 1, "start": now - 600, "end": now - 300, "tracked_seconds": 300, "untracked_seconds": 0, "reminders": 0,
            "checks": {"shoulder_tilt": {"alert_count": 0}},
            "segments": [seg("good", now - 600, now - 400), seg("drifting", now - 400, now - 396), seg("good", now - 396, now - 300)]}
    broken = {**good, "segments": [{"check": "shoulder_tilt", "state": "good", "start": 1}]}
    lines = [json.dumps(r) for r in (good, broken, {**good, "segments": None}, {**good, "tracked_seconds": None})]
    (folder / "session_history.jsonl").write_text("\n".join(lines) + "\n")
    asked = "".join(json.dumps(c) + "\n" for c in ({"cmd": "history", "t": now}, {"cmd": "sensitivity", "percent": 100}, {"cmd": "history"}))
    root = Path(__file__).resolve().parents[1]
    done = subprocess.run([sys.executable, str(root / "apps/engine/host.py"), "keel"], input=asked.encode(), capture_output=True,
                          timeout=60, env={**os.environ, "LOCALAPPDATA": str(tmp_path)})
    replies = [m for m in map(json.loads, done.stdout.splitlines()) if m["type"] in ("history", "error")]
    assert [m["type"] for m in replies] == ["history", "history"]
    leans = [[s for s in m["rows"][0]["segments"] if s["state"] == "drifting"] for m in replies]
    assert [len(m["rows"]) for m in replies] == [1, 1] and [len(x) for x in leans] == [0, 1]
