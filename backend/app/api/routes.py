"""JSON API. handle(method, path, query, body, user) -> (status, payload)."""
import json

from app.ai import assistant
from app.auth import service as auth
from app.config import settings
from app.database import db
from app.opportunities import service as opp
from app.tracker import service as tracker

with open(settings.DATA_DIR / "ui_strings.json", encoding="utf-8") as f:
    UI_STRINGS = json.load(f)

PUBLIC = {("GET", "/api/health"), ("GET", "/api/strings"), ("POST", "/api/auth/login"),
          ("GET", "/api/scholarships")}


def handle(method, path, query, body, token):
    path = path.rstrip("/") or "/"
    user = auth.user_from_token(token)
    if (method, path) not in PUBLIC and not path.startswith("/api/scholarships/") and user is None:
        return 401, {"error": "Login required"}

    if (method, path) == ("GET", "/api/health"):
        return 200, {"status": "ok", "gemini_key_set": bool(settings.GEMINI_API_KEY)}
    if (method, path) == ("GET", "/api/strings"):
        return 200, UI_STRINGS

    if (method, path) == ("POST", "/api/auth/login"):
        try:
            return 200, auth.login(body.get("username", ""))
        except ValueError as e:
            return 400, {"error": str(e)}
    if (method, path) == ("GET", "/api/auth/me"):
        return 200, {"id": user["id"], "username": user["username"], "language": user["language"]}
    if (method, path) == ("POST", "/api/auth/logout"):
        auth.logout(token)
        return 200, {"ok": True}
    if (method, path) == ("PUT", "/api/auth/language"):
        auth.set_language(user["id"], body.get("language", "en"))
        return 200, {"ok": True}

    if (method, path) == ("GET", "/api/scholarships"):
        g = lambda k, d="": (query.get(k, [d]) or [d])[0]
        return 200, opp.search(g("q"), g("cat", "all"), g("state", "all"))
    if method == "GET" and path.startswith("/api/scholarships/"):
        s = opp.get_by_id(path.rsplit("/", 1)[1])
        return (200, s) if s else (404, {"error": "Not found"})

    if (method, path) == ("GET", "/api/tracker"):
        return 200, tracker.list_for(user["id"])
    if (method, path) == ("POST", "/api/tracker"):
        try:
            s = tracker.add(user["id"], body.get("id", ""))
        except FileExistsError as e:
            return 409, {"error": str(e)}
        except LookupError as e:
            return 404, {"error": str(e)}
        msg = (f'Application for "{s["name"]}" added to tracker. '
               "Next: upload required documents and submit on portal.")
        db.execute("INSERT INTO chat_messages(user_id,role,text) VALUES(?,?,?)", (user["id"], "ai", msg))
        return 201, {"items": tracker.list_for(user["id"]), "message": msg}
    if method == "PUT" and path.startswith("/api/tracker/"):
        try:
            tracker.update_status(user["id"], path.rsplit("/", 1)[1], body.get("status", ""))
        except ValueError as e:
            return 400, {"error": str(e)}
        return 200, tracker.list_for(user["id"])
    if method == "DELETE" and path.startswith("/api/tracker/"):
        tracker.remove(user["id"], path.rsplit("/", 1)[1])
        return 200, tracker.list_for(user["id"])

    if (method, path) == ("POST", "/api/chat"):
        text = (body.get("message") or "").strip()[:500]
        if not text:
            return 400, {"error": "Empty message"}
        lang = body.get("lang", user["language"])
        out = assistant.respond(text, lang)
        db.execute("INSERT INTO chat_messages(user_id,role,text) VALUES(?,?,?)", (user["id"], "user", text))
        db.execute("INSERT INTO chat_messages(user_id,role,text) VALUES(?,?,?)", (user["id"], "ai", out["reply"]))
        return 200, out
    if (method, path) == ("GET", "/api/chat/history"):
        rows = db.query("SELECT role,text FROM chat_messages WHERE user_id=? ORDER BY id DESC LIMIT 30", (user["id"],))
        return 200, list(reversed(rows))
    if (method, path) == ("DELETE", "/api/chat/history"):
        db.execute("DELETE FROM chat_messages WHERE user_id=?", (user["id"],))
        return 200, {"ok": True}

    return 404, {"error": "Not found"}
