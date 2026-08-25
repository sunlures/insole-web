"""Supabase Authを使ったサインアップ/ログイン/セッション確認。
アクセストークンはhttponly Cookieに保存し、各リクエストでJWTとして検証する
(Supabaseに毎回問い合わせない = 高速)。

検証はSupabaseのJWKS(公開鍵一覧)エンドポイントから鍵を取得して行う
(固定の共有シークレットを.envに置く古い方式ではなく、ECC/RSA署名鍵に対応した
新しい方式。Supabase側で鍵がローテーションしても自動的に追従できる)。"""
from __future__ import annotations

import httpx
import jwt
from fastapi import Request

from . import config

COOKIE_NAME = "sb_access_token"

_jwks_client: jwt.PyJWKClient | None = None


def _get_jwks_client() -> jwt.PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        _jwks_client = jwt.PyJWKClient(
            f"{config.SUPABASE_URL}/auth/v1/.well-known/jwks.json", cache_keys=True
        )
    return _jwks_client


class AuthError(Exception):
    pass


def signup(email: str, password: str) -> dict:
    resp = httpx.post(
        f"{config.SUPABASE_URL}/auth/v1/signup",
        headers={"apikey": config.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
        json={"email": email, "password": password},
        timeout=10.0,
    )
    if resp.status_code >= 400:
        raise AuthError(resp.json().get("msg") or resp.json().get("error_description") or "サインアップに失敗しました")
    return resp.json()


def login(email: str, password: str) -> dict:
    resp = httpx.post(
        f"{config.SUPABASE_URL}/auth/v1/token",
        params={"grant_type": "password"},
        headers={"apikey": config.SUPABASE_ANON_KEY, "Content-Type": "application/json"},
        json={"email": email, "password": password},
        timeout=10.0,
    )
    if resp.status_code >= 400:
        raise AuthError(resp.json().get("error_description") or resp.json().get("msg") or "ログインに失敗しました")
    return resp.json()


def verify_access_token(token: str) -> dict:
    """アクセストークン(JWT)を検証し、含まれるユーザー情報を返す。無効ならAuthErrorを送出する。"""
    try:
        signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
        payload = jwt.decode(
            token, signing_key.key, algorithms=["ES256", "RS256"], audience="authenticated"
        )
    except jwt.PyJWTError as e:
        raise AuthError(f"セッションが無効です: {e}")
    return payload


def get_current_user(request: Request) -> dict | None:
    """現在ログイン中のユーザー情報({'sub': user_id, 'email': ...})を返す。未ログインならNone。"""
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    try:
        return verify_access_token(token)
    except AuthError:
        return None
