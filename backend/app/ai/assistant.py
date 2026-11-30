"""BIG BRO assistant. Rule-based answers (no key needed) + optional Gemini fallback."""
import json
import re
import urllib.request

from app.config import settings
from app.opportunities import service as opp

with open(settings.DATA_DIR / "knowledge_base.json", encoding="utf-8") as f:
    KB = json.load(f)

LANGS = ("en", "hi", "te", "ur")

GENERIC = {
    "en": "I can help with exams after MPC/BiPC/Commerce/Arts, scholarships, and specific questions. Try asking!",
    "hi": "Main help kar sakta hoon: MPC/BiPC/Commerce/Arts ke baad exams, scholarships, aur specific questions. Poochho!",
    "te": "Nenu help chestanu: MPC/BiPC/Commerce/Arts tarvata exams, scholarships, mariyu specific questions. Adagandi!",
    "ur": "Main help kar sakta hoon: MPC/BiPC/Commerce/Arts ke baad exams, scholarships, aur specific questions. Poochho!",
}
KEY_NOT_SET = {
    "en": "(Gemini key not set - add GEMINI_API_KEY in .env for open-ended answers.)",
    "hi": "(Gemini key set nahi hai - open-ended jawab ke liye .env me GEMINI_API_KEY daalo.)",
    "te": "(Gemini key set ledu - open-ended answers kosam .env lo GEMINI_API_KEY pettandi.)",
    "ur": "(Gemini key set nahi hai - open-ended jawab ke liye .env me GEMINI_API_KEY daalo.)",
}


def _pick(d, lang):
    return d.get(lang) or d["en"]


def find_sch(q):
    lq = q.lower()
    items = opp.get_all()
    for s in items:
        if any(k in lq for k in s["kw"]) or s["name"].lower().split(" ")[0] in lq:
            return s
    for s in items:
        for w in re.split(r"[\s()]+", s["name"].lower()):
            if len(w) > 3 and w in lq:
                return s
    return None


def _sch_reply(s, lq, lang):
    steps = "\n".join(f"{i + 1}. {x}" for i, x in enumerate(s["steps"]))
    n, p, pn = s["name"], s["portal"], s["portalName"]
    if re.search(r"last date|deadline|kab tak|kab close|last day|kab band", lq):
        r = {"en": f"{n}: Last date to apply is {s['deadline']}. Apply on {pn} ({p}).",
             "hi": f"{n}: Apply karne ki last date {s['deadline']} hai. {pn} ({p}) par apply karo.",
             "te": f"{n}: Apply cheyataniki last date {s['deadline']}. {pn} ({p}) lo apply cheyandi.",
             "ur": f"{n}: Apply karne ki last date {s['deadline']} hai. {pn} ({p}) par apply karo."}
    elif re.search(r"process|steps|kaise apply|kaise kare|how to apply|procedure|apply kaise", lq):
        r = {"en": f"{n} application process:\n{steps}\n\nApply here: {p}",
             "hi": f"{n} ka application process:\n{steps}\n\nYahan apply karo: {p}",
             "te": f"{n} application process:\n{steps}\n\nIkkada apply cheyandi: {p}",
             "ur": f"{n} ka application process:\n{steps}\n\nYahan apply karo: {p}"}
    elif re.search(r"document|docs|kaunse documents|kya chahiye|required|list", lq):
        d = ", ".join(s["docs"])
        r = {"en": f"{n} required documents: {d}.",
             "hi": f"{n} ke liye ye documents chahiye: {d}.",
             "te": f"{n} kosam ee documents kavali: {d}.",
             "ur": f"{n} ke liye ye documents chahiye: {d}."}
    elif re.search(r"portal|link|where|kahan apply|kahan se|website", lq):
        r = {"en": f"{n}: Apply on {pn} -> {p}", "hi": f"{n}: Apply {pn} par karo -> {p}",
             "te": f"{n}: {pn} lo apply cheyandi -> {p}", "ur": f"{n}: Apply {pn} par karo -> {p}"}
    elif re.search(r"eligib|who can apply|kon apply|kaun apply|criteria", lq):
        t = f"{n} eligibility: {s['eligibility']}. Amount: {s['amount']}."
        r = {k: t for k in LANGS}
    elif re.search(r"amount|kitna|kitne paisa|money|rupees", lq):
        r = {"en": f"{n}: Amount is {s['amount']}. Last date: {s['deadline']}.",
             "hi": f"{n}: Amount {s['amount']} hai. Last date: {s['deadline']}.",
             "te": f"{n}: Amount {s['amount']}. Last date: {s['deadline']}.",
             "ur": f"{n}: Amount {s['amount']} hai. Last date: {s['deadline']}."}
    else:
        base = f"{n}: {s['eligibility']}. Amount: {s['amount']}. Last date: {s['deadline']}."
        r = {"en": f"{base} Apply on {pn} ({p}). Ask me \"process\", \"documents\", \"last date\", or \"portal\" for details.",
             "hi": f"{base} Apply {pn} par ({p}). Aur details ke liye poochho \"process\", \"documents\", \"last date\", ya \"portal\".",
             "te": f"{base} {pn} lo apply cheyandi ({p}). Inka details kosam adagandi \"process\", \"documents\", \"last date\", leda \"portal\".",
             "ur": f"{base} Apply {pn} par ({p}). Aur details ke liye poochho \"process\", \"documents\", \"last date\", ya \"portal\"."}
    return _pick(r, lang)


def rule_based(q, lang):
    """Returns reply text, or None when no rule matched."""
    lq = q.lower()
    s = find_sch(q)
    if s:
        return _sch_reply(s, lq, lang)
    for pattern, key in [
        (r"mpc|maths physics chemistry|pcm", "mpc"),
        (r"bipc|biology|medical stream", "bipc"),
        (r"commerce|ca\b|cuet|bcom|bba", "commerce"),
        (r"arts|humanities|ba\b|upsc", "arts"),
        (r"scholar|yojana|scheme|scholarship", "scholarship"),
        (r"hello|hi\b|namaste|salam", "greeting"),
        (r"exam|jee|neet|test", "mpc"),
    ]:
        if re.search(pattern, lq):
            return _pick(KB[key], lang)
    return None


def ask_gemini(q, lang):
    """Optional open-ended answer. Only called when GEMINI_API_KEY is set."""
    names = {"en": "English", "hi": "Hindi (Roman script)", "te": "Telugu (Roman script)", "ur": "Urdu (Roman script)"}
    prompt = ("You are BIG BRO, a friendly assistant helping Indian students with scholarships, exams and "
              f"career choices. Answer briefly (max 6 lines) in {names.get(lang, 'English')}. "
              "If unsure, tell the student to verify on the official portal.\n\nStudent: " + q)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent"
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Content-Type": "application/json", "x-goog-api-key": settings.GEMINI_API_KEY})
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode())
    return data["candidates"][0]["content"]["parts"][0]["text"].strip()


def respond(q, lang="en"):
    lang = lang if lang in LANGS else "en"
    reply = rule_based(q, lang)
    if reply:
        return {"reply": reply, "source": "rules"}
    if settings.GEMINI_API_KEY:
        try:
            return {"reply": ask_gemini(q, lang), "source": "gemini"}
        except Exception as e:  # network/quota/etc. - never crash the chat
            return {"reply": _pick(GENERIC, lang) + f"\n(Gemini unavailable: {type(e).__name__})", "source": "rules"}
    return {"reply": _pick(GENERIC, lang) + "\n" + _pick(KEY_NOT_SET, lang), "source": "rules"}
