"""Demo auth: any username/password works. A user row + random session token is created."""
import secrets

from app.database import db


def login(username: str):
    username = (username or "").strip()[:40]
    if not username:
        raise ValueError("Username required")
    rows = db.query("SELECT * FROM users WHERE username=?", (username,))
    if rows:
        user = rows[0]
    else:
        uid = db.execute("INSERT INTO users(username) VALUES(?)", (username,))
        user = db.query("SELECT * FROM users WHERE id=?", (uid,))[0]
    token = secrets.token_hex(24)
    db.execute("INSERT INTO sessions(token,user_id) VALUES(?,?)", (token, user["id"]))
    return {"token": token, "user": {"id": user["id"], "username": user["username"], "language": user["language"]}}


def user_from_token(token: str):
    if not token:
        return None
    rows = db.query(
        "SELECT u.* FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token=?", (token,))
    return rows[0] if rows else None


def logout(token: str):
    db.execute("DELETE FROM sessions WHERE token=?", (token,))


def set_language(user_id: int, lang: str):
    if lang in ("en", "hi", "te", "ur"):
        db.execute("UPDATE users SET language=? WHERE id=?", (lang, user_id))
