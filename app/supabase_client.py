"""Supabaseクライアント。DBの読み書きはサービスロールキー(サーバー側のみで使う、
RLSを無視できる強い権限のキー)で行う。ブラウザには絶対に渡さないこと。"""
from supabase import Client, create_client

from . import config

_service_client: Client | None = None


def get_service_client() -> Client:
    global _service_client
    if _service_client is None:
        _service_client = create_client(config.SUPABASE_URL, config.SUPABASE_SERVICE_ROLE_KEY)
    return _service_client
