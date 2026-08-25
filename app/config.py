"""環境変数の読み込み。.envファイル(ローカル開発用)またはホスティング先の
環境変数(Render等、本番用)のどちらからでも同じように値を取得する。"""
import os

from dotenv import load_dotenv

load_dotenv()


def _require(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(
            f"環境変数 {name} が設定されていません。.env.example を参考に .env を作成してください。"
        )
    return value


SUPABASE_URL = _require("SUPABASE_URL")
SUPABASE_ANON_KEY = _require("SUPABASE_ANON_KEY")
SUPABASE_SERVICE_ROLE_KEY = _require("SUPABASE_SERVICE_ROLE_KEY")
# JWT検証はSUPABASE_URLから取得できる公開鍵(JWKS)で行うため、固定シークレットは不要

STRIPE_SECRET_KEY = _require("STRIPE_SECRET_KEY")
STRIPE_PUBLISHABLE_KEY = _require("STRIPE_PUBLISHABLE_KEY")
STRIPE_PRICE_ID = _require("STRIPE_PRICE_ID")
STRIPE_WEBHOOK_SECRET = _require("STRIPE_WEBHOOK_SECRET")

APP_BASE_URL = os.environ.get("APP_BASE_URL", "http://localhost:8000")
SESSION_SECRET = _require("SESSION_SECRET")
