"""サブスク状態(supabase_schema.sqlのsubscriptionsテーブル)の読み書き。
書き込みはStripe Webhookからのみ行う(app/billing.pyのhandle_webhook_event経由)。"""
from __future__ import annotations

from .supabase_client import get_service_client


def get_status(user_id: str) -> str:
    client = get_service_client()
    res = client.table("subscriptions").select("status").eq("user_id", user_id).limit(1).execute()
    if not res.data:
        return "none"
    return res.data[0]["status"]


def is_active(user_id: str) -> bool:
    return get_status(user_id) == "active"


def upsert(user_id: str, status: str, stripe_customer_id: str = None,
           stripe_subscription_id: str = None) -> None:
    client = get_service_client()
    row = {"user_id": user_id, "status": status}
    if stripe_customer_id:
        row["stripe_customer_id"] = stripe_customer_id
    if stripe_subscription_id:
        row["stripe_subscription_id"] = stripe_subscription_id
    client.table("subscriptions").upsert(row).execute()


def find_user_id_by_customer_id(stripe_customer_id: str) -> str | None:
    client = get_service_client()
    res = (
        client.table("subscriptions")
        .select("user_id")
        .eq("stripe_customer_id", stripe_customer_id)
        .limit(1)
        .execute()
    )
    return res.data[0]["user_id"] if res.data else None
