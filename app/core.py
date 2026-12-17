"""The core of the A/B test decision app: a two-proportion z-test (your Level 2 work, plain Python), with a minimum sample
so nobody ships on a lucky first day. sample() uses your cleaned test data. No web code here."""
import math
import random

import ab_data as DD

from app.my_set import SET   # Day 1 writes app/my_set.py with your set number;      # your set number: the shop whose test data sample() uses
TITLE = "A/B test decision"
MIN_EACH = 2000    # visitors per page before any winner
FIELDS = {"device": {"type": "choice", "choices": ["all", "mobile", "desktop"]},
          "visitors_a": {"type": "int", "min": 1, "max": 10_000_000}, "buyers_a": {"type": "int", "min": 0, "max": 10_000_000},
          "visitors_b": {"type": "int", "min": 1, "max": 10_000_000}, "buyers_b": {"type": "int", "min": 0, "max": 10_000_000}}
_M = {}            # the cleaned sessions, made once per run


def clean():
    """Your Level 2 cleaning: no copied rows, no bots, nobody who saw both pages."""
    if _M:
        return _M["rows"]
    raw = DD.raw_rows(SET); seen, rows = set(), []
    groups = {}
    for x in raw:
        groups.setdefault(x["user_id"], set()).add(x["variant"])
    for x in raw:
        if x["session_id"] in seen or x["user_id"].startswith("BOT") or len(groups[x["user_id"]]) > 1:
            continue
        seen.add(x["session_id"]); rows.append(x)
    _M["rows"] = rows
    return rows


def counts(device="all", last_day=DD.DAYS):
    """Visitors (people) and buyers per page, up to last_day."""
    v = {"A": set(), "B": set()}; b = {"A": set(), "B": set()}
    for x in clean():
        if x["day"] <= last_day and device in ("all", x["device"]):
            v[x["variant"]].add(x["user_id"])
            if x["bought"]:
                b[x["variant"]].add(x["user_id"])
    return {"device": device, "visitors_a": len(v["A"]), "buyers_a": len(b["A"]), "visitors_b": len(v["B"]), "buyers_b": len(b["B"])}


def predict(x):
    """x = device + visitors and buyers of A and B. Returns label, score (confidence 0-100) and the why."""
    va, ba, vb, bb = x["visitors_a"], x["buyers_a"], x["visitors_b"], x["buyers_b"]
    if ba > va or bb > vb:
        return {"label": "check the numbers", "score": 0, "why": ["buyers cannot be more than visitors"]}
    pa, pb = ba / va, bb / vb; p = (ba + bb) / (va + vb)
    se = math.sqrt(p * (1 - p) * (1 / va + 1 / vb)) or 1e-9
    z = (pb - pa) / se; conf = int(round(100 * math.erf(abs(z) / math.sqrt(2))))
    why = [f"A converts {100 * pa:.2f}%, B {100 * pb:.2f}% ({x['device']})", f"z = {z:.2f}"]
    if min(va, vb) < MIN_EACH:
        return {"label": "keep testing", "score": conf, "why": why + [f"each page needs {MIN_EACH} visitors first"]}
    if abs(z) < 1.96:
        return {"label": "keep testing", "score": conf, "why": why + ["the gap can still be luck (|z| under 1.96)"]}
    return {"label": "ship B" if z > 0 else "keep A", "score": conf, "why": why}


def sample(s, k):
    """Real counts of the cleaned test: a device and a cut-off day (day 1 to 14)."""
    r = random.Random(5100 + 23 * s + k)
    return counts(r.choice(["all", "mobile", "desktop"]), r.randint(1, DD.DAYS))


CASES = [   # 8 tests a senior analyst checked
    ({"device": "all", "visitors_a": 5000, "buyers_a": 150, "visitors_b": 5000, "buyers_b": 250}, "ship B"),
    ({"device": "mobile", "visitors_a": 6000, "buyers_a": 200, "visitors_b": 6000, "buyers_b": 280}, "ship B"),
    ({"device": "desktop", "visitors_a": 3000, "buyers_a": 180, "visitors_b": 3000, "buyers_b": 120}, "keep A"),
    ({"device": "all", "visitors_a": 4000, "buyers_a": 160, "visitors_b": 4000, "buyers_b": 100}, "keep A"),
    ({"device": "all", "visitors_a": 400, "buyers_a": 12, "visitors_b": 400, "buyers_b": 30}, "keep testing"),
    ({"device": "mobile", "visitors_a": 500, "buyers_a": 15, "visitors_b": 500, "buyers_b": 40}, "keep testing"),
    ({"device": "desktop", "visitors_a": 5000, "buyers_a": 300, "visitors_b": 5000, "buyers_b": 310}, "keep testing"),
    ({"device": "all", "visitors_a": 8000, "buyers_a": 400, "visitors_b": 8000, "buyers_b": 415}, "keep testing"),
]
