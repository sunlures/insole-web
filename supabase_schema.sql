-- Supabaseダッシュボード > SQL Editor に貼り付けて実行してください。
-- サブスク状態を保存するテーブル。書き込みはStripe Webhook(サービスロールキー)からのみ行う想定。

create table if not exists public.subscriptions (
  user_id uuid primary key references auth.users (id) on delete cascade,
  stripe_customer_id text,
  stripe_subscription_id text,
  status text not null default 'none',  -- 'active' | 'past_due' | 'canceled' | 'none'
  updated_at timestamptz not null default now()
);

alter table public.subscriptions enable row level security;

-- 本人は自分のサブスク状態だけ読める(書き込みはサービスロール経由のみ、ポリシーなし=不可)
create policy "read own subscription"
  on public.subscriptions for select
  using (auth.uid() = user_id);
