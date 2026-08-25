"""Stripe連携。Checkoutセッションの作成と、Webhookイベントの検証・反映を行う。
サブスク状態の実際の書き込みは、必ずWebhook経由(このファイルのhandle_event)で行う
— チェックアウト画面がブラウザ側で成功したように見えても、それだけでは
書き込みしない(Stripeからの正式な通知を信頼する)。"""
from __future__ import annotations

import stripe

from . import config, subscriptions

stripe.api_key = config.STRIPE_SECRET_KEY


def create_checkout_session(user_id: str, email: str) -> str:
    session = stripe.checkout.Session.create(
        mode="subscription",
        line_items=[{"price": config.STRIPE_PRICE_ID, "quantity": 1}],
        customer_email=email,
        client_reference_id=user_id,
        success_url=f"{config.APP_BASE_URL}/checkout/success",
        cancel_url=f"{config.APP_BASE_URL}/checkout/cancel",
        metadata={"user_id": user_id},
        subscription_data={"metadata": {"user_id": user_id}},
    )
    return session.url


def verify_webhook(payload: bytes, sig_header: str) -> stripe.Event:
    return stripe.Webhook.construct_event(payload, sig_header, config.STRIPE_WEBHOOK_SECRET)


def handle_event(event: dict) -> None:
    event_type = event["type"]
    obj = event["data"]["object"]

    if event_type == "checkout.session.completed":
        user_id = obj.get("client_reference_id") or (obj.get("metadata") or {}).get("user_id")
        if user_id:
            subscriptions.upsert(
                user_id, "active",
                stripe_customer_id=obj.get("customer"),
                stripe_subscription_id=obj.get("subscription"),
            )

    elif event_type in ("customer.subscription.updated", "customer.subscription.deleted"):
        customer_id = obj.get("customer")
        user_id = (obj.get("metadata") or {}).get("user_id") or subscriptions.find_user_id_by_customer_id(customer_id)
        if not user_id:
            return
        if event_type == "customer.subscription.deleted":
            status = "canceled"
        else:
            status = obj.get("status", "none")  # active / past_due / canceled / unpaid 等
        subscriptions.upsert(user_id, status, stripe_customer_id=customer_id, stripe_subscription_id=obj.get("id"))
