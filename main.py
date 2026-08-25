"""インソール生成サービスの土台(Phase 1: アカウント作成〜決済〜ログイン後の
プレースホルダー画面まで)。実際のSTL生成はまだ含まれない。"""
from __future__ import annotations

from fastapi import FastAPI, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app import auth, billing, config, subscriptions

app = FastAPI(title="Insole Web")
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


def render(request: Request, template: str, **ctx):
    user = auth.get_current_user(request)
    return templates.TemplateResponse(request, template, {"user": user, **ctx})


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return render(request, "index.html")


@app.get("/signup", response_class=HTMLResponse)
def signup_form(request: Request):
    return render(request, "signup.html")


@app.post("/signup")
def signup_submit(request: Request, email: str = Form(...), password: str = Form(...)):
    try:
        auth.signup(email, password)
    except auth.AuthError as e:
        return render(request, "signup.html", error=str(e))
    return render(request, "signup.html", message="確認メールを送信しました。メール内のリンクを開いてからログインしてください。")


@app.get("/login", response_class=HTMLResponse)
def login_form(request: Request):
    return render(request, "login.html")


@app.post("/login")
def login_submit(request: Request, email: str = Form(...), password: str = Form(...)):
    try:
        result = auth.login(email, password)
    except auth.AuthError as e:
        return render(request, "login.html", error=str(e))
    resp = RedirectResponse(url="/dashboard", status_code=303)
    resp.set_cookie(
        auth.COOKIE_NAME, result["access_token"],
        httponly=True, samesite="lax", secure=config.APP_BASE_URL.startswith("https"),
        max_age=result.get("expires_in", 3600),
    )
    return resp


@app.post("/logout")
def logout():
    resp = RedirectResponse(url="/", status_code=303)
    resp.delete_cookie(auth.COOKIE_NAME)
    return resp


@app.get("/pricing", response_class=HTMLResponse)
def pricing(request: Request):
    return render(request, "pricing.html")


@app.post("/checkout")
def checkout(request: Request):
    user = auth.get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    url = billing.create_checkout_session(user_id=user["sub"], email=user.get("email", ""))
    return RedirectResponse(url=url, status_code=303)


@app.get("/checkout/success", response_class=HTMLResponse)
def checkout_success(request: Request):
    return render(request, "checkout_success.html")


@app.get("/checkout/cancel", response_class=HTMLResponse)
def checkout_cancel(request: Request):
    return render(request, "checkout_cancel.html")


@app.post("/webhook/stripe")
async def stripe_webhook(request: Request):
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature", "")
    try:
        event = billing.verify_webhook(payload, sig_header)
    except Exception as e:
        return HTMLResponse(f"invalid webhook: {e}", status_code=400)
    billing.handle_event(event)
    return {"received": True}


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    user = auth.get_current_user(request)
    if not user:
        return RedirectResponse(url="/login", status_code=303)
    if not subscriptions.is_active(user["sub"]):
        return RedirectResponse(url="/pricing", status_code=303)
    return render(request, "dashboard.html")
