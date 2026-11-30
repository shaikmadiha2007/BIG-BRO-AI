"""Per-user application tracker stored in SQLite."""
from datetime import date

from app.database import db
from app.opportunities import service as opp

ALLOWED_STATUS = {
    "Applied - Pending Verification", "Documents Submitted", "Application Submitted",
    "Under Verification", "Approved ✅",
}


def _fmt(r):
    return {"id": r["scholarship_id"], "name": r["name"], "status": r["status"], "date": r["applied_on"]}


def list_for(user_id):
    return [_fmt(r) for r in db.query("SELECT * FROM applications WHERE user_id=? ORDER BY id", (user_id,))]


def add(user_id, scholarship_id):
    s = opp.get_by_id(scholarship_id)
    if not s:
        raise LookupError("Unknown scholarship")
    if db.query("SELECT 1 FROM applications WHERE user_id=? AND scholarship_id=?", (user_id, scholarship_id)):
        raise FileExistsError("Already tracked!")
    db.execute(
        "INSERT INTO applications(user_id,scholarship_id,name,status,applied_on) VALUES(?,?,?,?,?)",
        (user_id, s["id"], s["name"], "Applied - Pending Verification", date.today().strftime("%d/%m/%Y")))
    return s


def update_status(user_id, scholarship_id, status):
    if status not in ALLOWED_STATUS:
        raise ValueError("Invalid status")
    db.execute("UPDATE applications SET status=? WHERE user_id=? AND scholarship_id=?",
               (status, user_id, scholarship_id))


def remove(user_id, scholarship_id):
    db.execute("DELETE FROM applications WHERE user_id=? AND scholarship_id=?", (user_id, scholarship_id))
