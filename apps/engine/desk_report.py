"""Sensitivity, graph cleaning and weekly reports for the desk app. No clock, files or camera here, so all of it is testable.

Times are seconds since 1970; days and hours are this computer's local ones.
"""
import html
from datetime import datetime, timedelta

SENSITIVITY = 30        # percent, until the person changes it
JOIN = 2.0              # the reminder timer also forgives good moments this short
NAMES = {"shoulder_tilt": "Shoulders", "lateral_head_tilt": "Head", "slouch": "Height", "trunk_lean": "Trunk"}
CAUSES = {"shoulder_tilt": "uneven shoulders were", "lateral_head_tilt": "a tipped head was", "slouch": "sitting low was", "trunk_lean": "leaning to one side was"}
TIPS = {
    "shoulder_tilt": "Rest both forearms at the same height, and put the mouse closer to you.",
    "lateral_head_tilt": "Put the screen you use most straight in front of you, and don't hold a phone with your shoulder.",
    "slouch": "Sit back in the chair, and raise the screen until its top edge is near eye level.",
    "trunk_lean": "Move both feet flat to the floor and sit in the middle of the chair.",
}


def clamp(percent):
    return max(10, min(100, round(percent)))


def scaled(limits, percent):
    """The configured limits at this sensitivity: 1.6 times as wide at 30, 0.7 times at 100."""
    factor = 2 - 1.3 * clamp(percent) / 100
    return {name: {**limit, "threshold_value": limit["threshold_value"] * factor} for name, limit in limits.items()}


def shortest(percent):
    """Seconds a lean must last before the graph and the report count it: 8 at 30, 1 at 100."""
    return 11 - clamp(percent) / 10


def _merge(segments):
    out = []
    for s in segments:
        if out and out[-1]["state"] == s["state"]:
            out[-1]["end"] = max(out[-1]["end"], s["end"])
        else:
            out.append(dict(s))
    return out


def clean(segments, minimum):
    """Joins leans with only a short good moment between them, then counts leans under `minimum` seconds as good."""
    result = []
    for check in dict.fromkeys(s["check"] for s in segments):
        own = [dict(s) for s in segments if s["check"] == check]
        for before, s, after in zip(own, own[1:], own[2:]):
            if s["state"] == "good" and before["state"] == after["state"] == "drifting" and s["end"] - s["start"] <= JOIN:
                s["state"] = "drifting"
        own = _merge(own)
        for s in own:
            if s["state"] == "drifting" and s["end"] - s["start"] < minimum:
                s["state"] = "good"
        result += _merge(own)
    return result


def _union(spans):
    out = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _within(spans, a, b):
    return sum(max(0.0, min(end, b) - max(start, a)) for start, end in spans)


def _hour(n):
    return f"{(n - 1) % 12 + 1}\u00a0{'am' if n % 24 < 12 else 'pm'}"


def spell(seconds):
    """Same words and rounding as `spell` in both apps, since they show the same figures side by side."""
    s = round(seconds)
    if s < 60:
        return f"{s} s"
    hours, minutes = s // 3600, s % 3600 // 60
    return " ".join([f"{hours} h"] * (hours > 0) + [f"{minutes} min"] * (minutes > 0))


def weeks(rows, now, count=12):
    """Reports for this week and earlier ones that have a session, newest first. Weeks start on Monday."""
    today = datetime.fromtimestamp(now).date()
    monday = today - timedelta(days=today.weekday())
    reports = []
    for back in range(count):
        first = monday - timedelta(days=7 * back)
        report = _week(rows, first)
        if back == 0 or report["tracked"] >= 1:
            reports.append(report)
    return reports


def _week(rows, first):
    edges = [datetime.combine(first + timedelta(days=i), datetime.min.time()).timestamp() for i in range(8)]
    start, end = edges[0], edges[-1]
    rows = [r for r in rows if r["start"] is not None and r["start"] < end and (r["end"] or r["start"]) > start]
    segments = [s for r in rows for s in r["segments"]]
    seen = _union((s["start"], s["end"]) for s in segments if s["state"] != "unavailable")
    leans = [s for s in segments if s["state"] == "drifting"]
    past = _union((s["start"], s["end"]) for s in leans)

    parts, spans = {}, {}
    for name in NAMES:
        spans[name] = _union((s["start"], s["end"]) for s in leans if s["check"] == name)
        seconds = _within(spans[name], start, end)
        if any(s["check"] == name and s["state"] != "unavailable" for s in segments):
            parts[name] = {"past": seconds, "reminders": 0}
    for r in rows:
        if start <= r["start"] < end:       # reminders are counted per session, without a time
            for name, seen_check in r["checks"].items():
                if name in parts:
                    parts[name]["reminders"] += seen_check.get("alert_count", 0)

    top = max(parts, key=lambda n: parts[n]["past"], default=None)
    top = top if top and parts[top]["past"] >= 60 else None
    hours = {}
    for day in range(7):
        for hour in range(24):
            a = datetime.combine(first + timedelta(days=day), datetime.min.time()).replace(hour=hour).timestamp()
            hours[hour] = hours.get(hour, 0) + _within(spans.get(top, []), a, a + 3600)
    worst = max(hours, key=hours.get)
    days = [{"day": (first + timedelta(days=i)).isoformat(), "tracked": _within(seen, a, b), "past": _within(past, a, b)}
            for i, (a, b) in enumerate(zip(edges, edges[1:]))]
    report = {
        "start": first.isoformat(), "end": (first + timedelta(days=6)).isoformat(), "days": days,
        "tracked": _within(seen, start, end), "past": _within(past, start, end),
        "reminders": sum(p["reminders"] for p in parts.values()), "sessions": len(rows),
        "longest": max((min(s["end"], end) - max(s["start"], start) for s in leans if s["end"] > start and s["start"] < end), default=0),
        "parts": [{"check": n, **p} for n, p in parts.items()],
        "hour": f"{_hour(worst)} and {_hour(worst + 1)}" if hours[worst] >= 60 else None,
    }
    report["level"] = 1 - report["past"] / report["tracked"] if report["tracked"] >= 60 else None
    report["tip"] = TIPS[top] if top else None
    report["summary"] = _summary(report, top)
    return report


def _summary(report, top):
    if report["level"] is None:
        return "Not enough measured yet. Finish a session of a few minutes and it will show here."
    text = f"You sat inside your limits for {percent(report['level'])} of the {spell(report['tracked'])} measured."
    if top:
        text += f" When you went past one, {CAUSES[top]} the main reason" + (f", most often between {report['hour']}." if report["hour"] else ".")
    return text


def percent(share):
    """Never rounds a week with leans up to 100."""
    return "100%" if share >= 1 else f"{min(99, round(share * 100))}%"


def page(report, app):
    """One printable page. It has no name in it and loads nothing from the internet."""
    day = lambda iso, form: datetime.fromisoformat(iso).strftime(form).lstrip("0")      # noqa: E731
    tallest = max([d["tracked"] for d in report["days"]] + [1])
    bars = "".join(
        f"<tr><th>{day(d['day'], '%A')}</th><td class=bar><i style='width:{(d['tracked'] - d['past']) / tallest * 100:.1f}%'></i>"
        f"<b style='width:{d['past'] / tallest * 100:.1f}%'></b></td><td>{spell(d['tracked']) if d['tracked'] >= 1 else 'nothing measured'}</td>"
        f"<td>{spell(d['past']) if d['past'] >= 1 else '–'}</td></tr>" for d in report["days"])
    parts = "".join(f"<tr><th>{NAMES[p['check']]}</th><td>{spell(p['past'])}</td><td>{p['reminders']}</td></tr>" for p in report["parts"])
    figures = [("Time measured", spell(report["tracked"])), ("Inside your limits", percent(report["level"]) if report["level"] is not None else "–"),
               ("Reminders", report["reminders"]), ("Longest lean", spell(report["longest"]) if report["longest"] else "–")]
    top = "".join(f"<div><span>{name}</span><strong>{value}</strong></div>" for name, value in figures)
    dates = f"{day(report['start'], '%d %B')} to {day(report['end'], '%d %B %Y')}"
    tip = f"<h2>Try this next week</h2><p>{html.escape(report['tip'])}</p>" if report["tip"] else ""
    app = html.escape(app)
    return f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width"><title>{app} report, {dates}</title>
<style>
*{{box-sizing:border-box;print-color-adjust:exact;-webkit-print-color-adjust:exact}}
body{{font:16px/1.5 system-ui,"Segoe UI",sans-serif;color:#16181b;background:#f4f1ea;max-width:820px;margin:0 auto;padding:48px 32px}}
h1{{font-size:40px;font-weight:500;letter-spacing:-.02em;line-height:1.1;margin:0}} h2{{font-size:20px;font-weight:600;margin:36px 0 8px}} p{{margin:8px 0;max-width:62ch}}
.top{{display:flex;flex-wrap:wrap;gap:16px 40px;margin:28px 0;padding:20px 0;border-block:1px solid #16181b33}} .top span{{display:block;font-size:14px;color:#55585c}} .top strong{{font-size:30px;font-weight:400}}
table{{border-collapse:collapse;width:100%}} th,td{{text-align:left;padding:8px 16px 8px 0;border-bottom:1px solid #16181b1f;font-weight:400;font-variant-numeric:tabular-nums;white-space:nowrap}} thead th{{font-size:14px;color:#55585c}}
.bar{{width:46%}} .bar i,.bar b{{display:inline-block;height:14px;vertical-align:middle;background:#8d9399}} .bar b{{background:#c8692b}}
.small{{font-size:14px;color:#55585c;margin-top:36px}} button{{font:inherit;padding:8px 18px;border:0;border-radius:99px;background:#16181b;color:#fff;cursor:pointer;margin-top:20px}}
@media print{{button{{display:none}} body{{background:#fff;padding:0}} tr,h2{{break-inside:avoid}}}}
</style>
<h1>{app} weekly report</h1><p>{dates}</p>
<div class=top>{top}</div><p>{html.escape(report['summary'])}</p>{tip}
<h2>Each day</h2><table><thead><tr><th>Day</th><th>Grey: inside your limits. Orange: past one.</th><th>Measured</th><th>Past a limit</th></tr></thead><tbody>{bars}</tbody></table>
<h2>Each check</h2><table><thead><tr><th>Check</th><th>Past its limit</th><th>Reminders</th></tr></thead><tbody>{parts}</tbody></table>
<p class=small>Only time with the camera on is counted, and short leans are left out. Each session keeps the limits it was measured with, so weeks measured with different sensitivity do not compare well. Limits are estimates. This is not medical advice.</p>
<button onclick="print()">Print or save as PDF</button></html>"""
