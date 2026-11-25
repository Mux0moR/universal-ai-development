# Record of Processing Activities (RoPA) & Subprocessor Registry

> Template compliant with **GDPR Art. 30**, **UK GDPR**, **CCPA/CPRA**, and **152-FZ**.
> Complete and include in the client B2B Handover Package (`handover/`).

## 1. Data Controller & Operator Details
- **Legal Entity / Operator**: `<CLIENT_LEGAL_NAME>`
- **Primary Jurisdiction(s)**: `EU_GDPR`, `EPRIVACY`, `UK_GDPR`, `US_CCPA_CPRA`, `RU_152FZ`
- **Privacy Contact / DPO Email**: `<privacy@client-domain.com>`

---

## 2. Processing Activities Inventory (RoPA)

| Activity | Purpose & Lawful Basis | Data Categories | Retention / TTL | Technical Controls |
| :--- | :--- | :--- | :--- | :--- |
| Conversational AI Support | Legitimate interest / Contractual necessity | Telegram `user_id`, dialog turns | Sliding window (`7200s` default) | `/export_data` (JSON), `/forget` (hard delete), `PIIRedactingFilter` on logs |
| Multimodal Voice/Video STT | User-initiated request | Transient audio/video streams | `0s` persistent disk storage | In-memory processing; immediate buffer deletion |
| Knowledge Base Audit Log | Security & accountability | Admin `user_id`, `username`, filename | `365 days` (`AUDIT_LOG_RETENTION_DAYS`) | Automated pruning via `prune_old_logs()` |
| Web Analytics / Cookies *(if applicable)* | Explicit Opt-In consent (`ePrivacy`) | Pseudonymous session ID | Bounded per `privacy-policy.json` | Opt-In gate + `Sec-GPC: 1` honoring (`CCPA/CPRA`) |

---

## 3. Authorized Subprocessors & Cross-Border Safeguards

| Subprocessor | Service Role | Processing Tier / Safeguards | Transfer Mechanism |
| :--- | :--- | :--- | :--- |
| **Google Cloud / Gemini API** | LLM reasoning & multimodal STT | Paid API tier (`zeroModelTrainingApiTier: true`) | Google Cloud DPA + Standard Contractual Clauses (SCCs) / UK IDTA |
| **Telegram Messenger** | User messaging transport | TLS-encrypted Bot API transport | Telegram Privacy Policy & User Terms |
| **Client VPS / Database Host** | Primary SQLite / PostgreSQL storage | Non-root Docker, local encrypted disk | Primary residency controlled directly by Operator (`152-FZ Art. 18(5)`) |

---

## 4. Data Subject Rights Execution SLA
- **Right of Access & Portability (GDPR Art. 15/20, CCPA Right to Know)**: Self-service `/export_data` (instant JSON) or manual fulfillment within `<= 30 days`.
- **Right to Erasure (GDPR Art. 17, CCPA Right to Delete, 152-FZ Art. 21)**: Instant self-service `/forget` or `/clear`.
- **Do Not Sell / Share & GPC (CCPA/CPRA)**: Honored automatically via `Sec-GPC: 1` and `doNotSellOrShareSupport: true`.
