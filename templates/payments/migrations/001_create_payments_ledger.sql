-- Migration: Idempotent Two-Phase Payment Ledger & Webhook Deduplication
-- Standards: standards/SUPABASE.md (Mandatory RLS) & standards/PAYMENTS.md

CREATE TABLE IF NOT EXISTS public.payment_intents (
    intent_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    idempotency_key TEXT NOT NULL UNIQUE,
    user_id UUID NOT NULL,
    provider TEXT NOT NULL,
    provider_payment_id TEXT,
    amount_minor BIGINT NOT NULL CHECK (amount_minor > 0),
    currency CHAR(3) NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('CREATED', 'IN_FLIGHT', 'COMMITTED', 'FAILED', 'REFUNDED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS public.payment_webhook_events (
    provider TEXT NOT NULL,
    provider_event_id TEXT NOT NULL,
    intent_id UUID NOT NULL REFERENCES public.payment_intents(intent_id) ON DELETE CASCADE,
    target_status TEXT NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (provider, provider_event_id)
);

CREATE INDEX IF NOT EXISTS idx_payment_intents_user_status
    ON public.payment_intents (user_id, status);

CREATE INDEX IF NOT EXISTS idx_payment_intents_stale_inflight
    ON public.payment_intents (status, updated_at)
    WHERE status = 'IN_FLIGHT';

-- Mandatory Row Level Security (RLS)
ALTER TABLE public.payment_intents ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.payment_webhook_events ENABLE ROW LEVEL SECURITY;

-- End users may only read their own payment records; writes restricted to backend service_role
CREATE POLICY "Users can view own payment intents"
    ON public.payment_intents
    FOR SELECT
    TO authenticated
    USING (auth.uid() = user_id);
