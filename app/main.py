import hashlib
import hmac
import os
import secrets
import time
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .analytics import AnalyzeError, compute, demo_df, load

MAX_BYTES = 10 * 1024 * 1024
SESSION_TTL = 12 * 3600
COOKIE = "bd_session"
STATIC = Path(__file__).parent / "static"
PUBLIC_PATHS = {"/health", "/login", "/static/logo.png", "/static/logo-mark.png"}

app = FastAPI(title="Business Dashboard", docs_url=None, redoc_url=None, openapi_url=None)
_fails: dict[str, list[float]] = {}


# ---------- احراز هویت (رمز ورود از متغیر محیطی ACCESS_PASSWORD) ----------
def _password() -> str:
    return os.environ.get("ACCESS_PASSWORD", "")


def _key() -> bytes:
    base = os.environ.get("SECRET_KEY") or ("k:" + _password())
    return hashlib.sha256(base.encode()).digest()


def _sign(ts: str) -> str:
    return hmac.new(_key(), ts.encode(), hashlib.sha256).hexdigest()


def _make_token() -> str:
    ts = str(int(time.time()))
    return f"{ts}.{_sign(ts)}"


def _valid(token: str | None) -> bool:
    if not token or "." not in token or not _password():
        return False
    ts, sig = token.split(".", 1)
    if not ts.isdigit() or not hmac.compare_digest(sig, _sign(ts)):
        return False
    return time.time() - int(ts) < SESSION_TTL


@app.middleware("http")
async def guard(request: Request, call_next):
    path = request.url.path
    if path not in PUBLIC_PATHS and not _valid(request.cookies.get(COOKIE)):
        if path.startswith("/api/"):
            resp = JSONResponse({"error": "ابتدا وارد شوید."}, status_code=401)
        else:
            resp = RedirectResponse("/login", status_code=303)
    else:
        resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline'; img-src 'self' data:; form-action 'self'"
    )
    return resp


@app.get("/login")
def login_page():
    return FileResponse(STATIC / "login.html")


@app.post("/login")
async def login(request: Request, password: str = Form("")):
    if not _password():
        return JSONResponse({"error": "رمز ورود روی سرور تنظیم نشده است (ACCESS_PASSWORD)."}, status_code=503)
    ip = request.client.host if request.client else "?"
    now = time.time()
    recent = [t for t in _fails.get(ip, []) if now - t < 600]
    if len(recent) >= 5:
        return RedirectResponse("/login?e=2", status_code=303)
    if not hmac.compare_digest(password.encode(), _password().encode()):
        _fails[ip] = recent + [now]
        return RedirectResponse("/login?e=1", status_code=303)
    _fails.pop(ip, None)
    resp = RedirectResponse("/", status_code=303)
    resp.set_cookie(COOKIE, _make_token(), max_age=SESSION_TTL, httponly=True,
                    secure=request.url.scheme == "https", samesite="lax")
    return resp


@app.get("/logout")
def logout():
    resp = RedirectResponse("/login", status_code=303)
    resp.delete_cookie(COOKIE)
    return resp


# ---------- API ----------
@app.get("/health")
def health():
    return {"ok": True}


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...), target: float | None = Form(None)):
    if not file.filename.lower().endswith((".xlsx", ".xls", ".csv")):
        raise HTTPException(400, "فقط فایل xlsx یا csv مجاز است.")
    data = await file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "حجم فایل بیشتر از ۱۰ مگابایت است.")
    try:
        return compute(load(data, file.filename), target)
    except AnalyzeError as e:
        return JSONResponse({"error": str(e)}, status_code=422)


@app.get("/api/demo")
def demo(target: float | None = None):
    return compute(demo_df(), target)


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
