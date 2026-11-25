# Payment Layer Reference Blueprint

> Provider-agnostic, idempotent payment layer built per [standards/PAYMENTS.md](../../standards/PAYMENTS.md) and [standards/PRIVACY.md](../../standards/PRIVACY.md).

---

## Components

| File | Purpose |
| :--- | :--- |
| `models.py` | Strict integer minor-unit `Money`, `PaymentStatus` state machine, `CheckoutIntent`, `WebhookEvent`, `ReceiptItem` |
| `provider.py` | `PaymentProvider` Protocol, `verify_hmac_sha256_signature()` (constant-time + replay check), `MockPaymentProvider` |
| `ledger.py` | Async SQLite `PaymentLedger` enforcing Two-Phase Intent (`CREATED` -> `IN_FLIGHT` -> `COMMITTED` / `FAILED` / `REFUNDED`), webhook deduplication, and stale-intent reconciliation |
| `migrations/001_create_payments_ledger.sql` | Production PostgreSQL / Supabase schema with mandatory Row Level Security (`ENABLE ROW LEVEL SECURITY`) |

---

## Supported Gateway Patterns

### 1. Telegram Stars (`XTR`) & Bot Payments
- Set `currency="XTR"` (`amount_minor` = integer Stars count).
- Answer `pre_checkout_query` within `< 2s` (Telegram hard limit is `10s`).
- Persist `telegram_payment_charge_id` as `provider_payment_id` for `bot.refund_star_payment()`.

### 2. Stripe / Paddle / Lemon Squeezy (EU / UK / US)
- Use **Paddle** or **Lemon Squeezy** (Merchant of Record) when you want global VAT/Sales Tax invoicing handled automatically.
- For **Stripe**, pass `idempotency_key` on `checkout.sessions.create` and verify `Stripe-Signature` against the **raw HTTP request body bytes** (`await request.body()`).

### 3. YooKassa / CloudPayments / Prodamus (RF 54-ФЗ / НПД)
- Populate `CheckoutIntent.receipt_items` (`ReceiptItem`) so the gateway emits fiscal 54-FZ / self-employed NPD receipts automatically.
- Route webhook callbacks through `verify_hmac_sha256_signature` / provider IP allowlists and deduplicate via `PaymentLedger.apply_webhook_event()`.
