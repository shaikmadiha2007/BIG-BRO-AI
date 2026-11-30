"""Scholarship catalogue + search/filter (data in app/data/scholarships.json)."""
import json

from app.config import settings

with open(settings.DATA_DIR / "scholarships.json", encoding="utf-8") as f:
    SCHOLARSHIPS = json.load(f)


def get_all():
    return SCHOLARSHIPS


def get_by_id(sid):
    return next((s for s in SCHOLARSHIPS if s["id"] == sid), None)


def search(q="", cat="all", state="all"):
    q = (q or "").lower()
    out = []
    for s in SCHOLARSHIPS:
        hay = (s["name"] + s["eligibility"] + s["state"] + " ".join(s["docs"])).lower()
        if q in hay and (cat in ("all", "", None) or s["cat"] == cat) and (state in ("all", "", None) or s["state"] == state):
            out.append(s)
    return out
