import json

import pytest

from poise.stats import (
    EMPTY, format_duration, format_ratio, load_session_summary,
    summarize_session,
)


def _session(**kinds):
    """kinds: name -> (good_seconds, flagged_seconds, alert_count)"""
    return {
        "session_start": 1700000000.0,
        "session_end": 1700000600.0,
        "deviations": {
            name: {
                "good_seconds": good,
                "flagged_seconds": flagged,
                "alert_count": alerts,
                "longest_alert_duration": 0.0,
            }
            for name, (good, flagged, alerts) in kinds.items()
        },
    }


def test_single_deviation_summary():
    summary = summarize_session(_session(slouch=(90.0, 10.0, 3)))
    assert summary.has_data
    assert summary.monitored_seconds == pytest.approx(100.0)
    assert summary.good_ratio == pytest.approx(0.9)
    assert summary.alert_count == 3


def test_parallel_deviations_do_not_inflate_duration():
    """Four deviation types measure the SAME session concurrently. Summing
    their seconds would report a ten-minute session as forty minutes."""
    summary = summarize_session(_session(
        slouch=(90.0, 10.0, 1), forward_head=(80.0, 20.0, 2),
        shoulder_tilt=(95.0, 5.0, 0), lateral_head_tilt=(85.0, 15.0, 1),
    ))
    assert summary.monitored_seconds == pytest.approx(100.0)
    assert summary.alert_count == 4
    assert summary.good_ratio == pytest.approx(0.875)


def test_no_measured_time_is_no_data():
    assert summarize_session(_session(slouch=(0.0, 0.0, 0))) == EMPTY
    assert summarize_session({"deviations": {}}) == EMPTY
    assert summarize_session({}) == EMPTY
    assert summarize_session(None) == EMPTY
    assert summarize_session([1, 2, 3]) == EMPTY


def test_booleans_are_not_counted_as_numbers():
    """JSON true is an int in Python. Counting it would invent a second of
    good posture and a phantom reminder."""
    data = {"deviations": {"slouch": {
        "good_seconds": True, "flagged_seconds": True, "alert_count": True}}}
    assert summarize_session(data) == EMPTY


def test_malformed_entries_are_skipped_not_raised():
    data = {"deviations": {
        "slouch": {"good_seconds": 90.0, "flagged_seconds": 10.0, "alert_count": 1},
        "broken": "not a dict",
        "partial": {"good_seconds": "abc"},
    }}
    summary = summarize_session(data)
    assert summary.has_data
    assert summary.alert_count == 1


def test_load_missing_and_corrupt_files_never_raise(tmp_path):
    missing = tmp_path / "nope.json"
    assert load_session_summary(missing) == EMPTY

    corrupt = tmp_path / "session_stats.json"
    corrupt.write_text("{not json", encoding="utf-8")
    assert load_session_summary(corrupt) == EMPTY

    good = tmp_path / "good.json"
    good.write_text(json.dumps(_session(slouch=(90.0, 10.0, 2))), encoding="utf-8")
    assert load_session_summary(good).alert_count == 2


@pytest.mark.parametrize("seconds,expected", [
    (0, "0s"), (42, "42s"), (59.9, "59s"), (60, "1 min"),
    (420, "7 min"), (3600, "1h 00m"), (4800, "1h 20m"), (-5, "0s"),
])
def test_format_duration(seconds, expected):
    assert format_duration(seconds) == expected


@pytest.mark.parametrize("ratio,expected", [
    (0.0, "0%"), (0.875, "88%"), (1.0, "100%"), (5.0, "100%"), (-1.0, "0%"),
])
def test_format_ratio_clamps(ratio, expected):
    assert format_ratio(ratio) == expected
