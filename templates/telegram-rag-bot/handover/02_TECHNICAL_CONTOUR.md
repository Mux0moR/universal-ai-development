# B2B Handover Package — Contour 2: Technical & Disaster Recovery
## Технический контур, спецификации и регламент аварийного восстановления

**Проект**: Автономный мультимодальный Telegram-ассистент с Wiki-first RAG («Smart Bot»)
**Версия релиза**: `v1.0.0-golden`
**Технологический стек**: Python 3.12/3.14, Aiogram 3.14, Google Gemini API (`gemini-3.5-flash-lite`, `gemini-embedding-001`), SQLite3 WAL, Docker, Cloudflare Zero Trust

---

## 1. Архитектурная схема и инвентарь компонентов

```mermaid
flowchart TD
    subgraph ClientLayer["Канал пользователей и Администрации"]
        TG_USER["Пользователь Telegram"]
        TG_ADMIN["Администратор / Штаб Wiki"]
    end

    subgraph SecurityBorder["Периметр безопасности (Zero-Trust)"]
        CF["Cloudflare Zero Trust Edge\n(DDoS Shield & TLS Termination)"]
        CFTUNNEL["cloudflared daemon\n(Outbound Tunnel, Zero Ingress Ports)"]
        UFW["Linux UFW Firewall\n(Default Deny Incoming)"]
    end

    subgraph ContainerLayer["Изолированный Docker-контейнер (UID 1000)"]
        DISPATCHER["Aiogram 3.14 Dispatcher\n(Long Polling / Webhook aiohttp)"]
        DEBOUNCE["Debounce Middleware\n(Буферизация очередей сообщений)"]
        THROTTLE["Throttling Middleware\n(Защита от флуда и спама)"]
        I18N["i18n Engine\n(6 языков: EN, DE, FR, FI, RU, KA)"]

        ADMIN_DOCS["Knowledge Ops Controller\n(/admin, /docs, Drag-and-Drop)"]
        RAG["Wiki-First RAG Engine\n(H2/H3 Section Chunking & Cosine Sim)"]
        STT["Multimodal Speech Extractor\n(Strict Speech-Only STT prompt)"]
    end

    subgraph StorageLayer["Персистентный локальный слой (Host Volume)"]
        DOCS["docs/\n(Markdown База Знаний)"]
        VEC_INDEX["storage/vector_index.json\n(Кэш семантических эмбеддингов)"]
        SQLITE_AUDIT["storage/audit_log.sqlite3\n(Аудит-лог операций Knowledge Ops)"]
        SQLITE_MEM["storage/dialog_memory.sqlite3\n(Скользящее окно диалогов 10 реплик)"]
    end

    subgraph CloudAI["Google Cloud Frontier AI"]
        GEMINI_LLM["Gemini 3.5 Flash Lite\n(Генерация ответов и STT речи)"]
        GEMINI_EMB["Gemini Embedding 001\n(Векторизация текстов статей)"]
    end

    TG_USER <-->|Telegram API| DISPATCHER
    TG_ADMIN <-->|Telegram API| DISPATCHER
    CFTUNNEL -.->|Internal Bridge:8080| DISPATCHER

    DISPATCHER --> DEBOUNCE --> THROTTLE --> I18N
    I18N --> ADMIN_DOCS
    I18N --> RAG
    I18N --> STT

    ADMIN_DOCS -->|Write / Delete / Sanitize| DOCS
    ADMIN_DOCS -->|Record event| SQLITE_AUDIT
    RAG -->|Read articles| DOCS
    RAG <-->|Cache| VEC_INDEX
    RAG <-->|Embedding Vectors| GEMINI_EMB
    RAG <-->|Grounded Synthesis| GEMINI_LLM
    STT <-->|Audio / Video In-flight| GEMINI_LLM
    DISPATCHER <-->|Context State| SQLITE_MEM
```

---

## 2. Аппаратные требования и сайзинг VPS

| Параметр | Минимальные требования | Рекомендуемая конфигурация | Примечание |
|---|---|---|---|
| **CPU** | 1 vCPU (x86_64 или ARM64) | 2 vCPU | Асинхронное ядро не требует тяжелых локальных вычислений |
| **RAM** | 1024 МБ (1 ГБ) | 2048 МБ (2 ГБ) | Фактическое потребление контейнера в проде: ~150–220 МБ |
| **Дисковое хранилище** | 10 ГБ SSD | 25 ГБ NVMe | База знаний, логи, векторный индекс, 14-дневные архивы |
| **Операционная система** | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS / Debian 12 | Очищенный образ с поддержкой Docker |
| **Сетевой интерфейс** | 100 Мбит/с | 1 Гбит/с | Внешний IP (статический для SSH) |

---

## 3. Спецификация переменных окружения (`.env.production`)

| Переменная | Обязательность | Значение по умолчанию | Описание и требования безопасности |
|---|---|---|---|
| `BOT_TOKEN` | **Да** | — | Секретный токен Telegram Bot API от `@BotFather`. Маскируется в логах. |
| `BOT_MODE` | Нет | `polling` | Режим работы: `polling` (Zero-Ingress) или `webhook`. |
| `WEBHOOK_URL` | Условно | `""` | Полный публичный URL для вебхука (при `BOT_MODE=webhook`). |
| `WEBHOOK_SECRET` | Условно | `""` | Секретный ключ заголовка `X-Telegram-Bot-Api-Secret-Token`. |
| `GEMINI_API_KEY` | **Да** | — | API-ключ Google AI Studio. Имеет тип `SecretStr`, никогда не логируется. |
| `GEMINI_MODEL` | Нет | `gemini-3.5-flash-lite` | Рабочая языковая модель для RAG и распознавания речи. |
| `GEMINI_EMBEDDING_MODEL` | Нет | `gemini-embedding-001` | Модель семантических векторных эмбеддингов базы знаний. |
| `ADMIN_CHAT_ID` | Нет | `None` | Telegram Chat ID группы редакции («Штаб») для оповещений и загрузок. |
| `ADMIN_USER_IDS` | Нет | `""` | Список Telegram ID администраторов через запятую. |
| `RATE_LIMIT_DELAY` | Нет | `1.0` | Минимальный интервал между запросами от одного пользователя (сек). |
| `DEBOUNCE_DELAY` | Нет | `1.5` | Окно ожидания склейки нескольких быстрых сообщений пользователя (сек). |
| `MAX_FILE_SIZE_BYTES` | Нет | `20971520` (20 МБ) | Лимит размера загружаемых файлов в Telegram Bot API. |
| `DOCS_DIR` | Нет | `docs` | Директория со статьями базы знаний Markdown. |
| `STORAGE_DIR` | Нет | `storage` | Директория с локальными базами SQLite и векторным кэшем. |

---

## 4. Меры информационной безопасности и аудит AppSec

Разработано выпускником программы **«Специалист по кибербезопасности 2.0»** (Ingvar Kraemer) с реализацией концепции эшелонированной обороны (Defense-in-Depth):

1. **Защита от Path Traversal (OWASP Top 10: A01:2021-Broken Access Control)**:
   - В модуле `src/handlers/admin_docs.py` реализована функция `sanitize_filename()`.
   - Имена файлов очищаются регулярным выражением `[^a-zA-Z0-9_\-\.]` и обрезаются через `os.path.basename()`.
   - Попытки атак вида `../../etc/passwd` или `..\\windows\\win.ini` полностью нейтрализуются.

2. **Защита секретов и токенов (Secret Masking)**:
   - Токены `BOT_TOKEN`, `GEMINI_API_KEY` и `WEBHOOK_SECRET` инкапсулированы в `pydantic.SecretStr`.
   - При выводе конфигурации в логи или консоль значения автоматически маскируются (`**********`).

3. **Изоляция контейнера (Least Privilege Containerization)**:
   - Приложение работает в Docker от непривилегированного пользователя `appuser` (UID 1000).
   - В `docker-compose.prod.yml` установлен флаг `no-new-privileges:true`.

4. **Защита от флуда и DoS-атак**:
   - `ThrottlingMiddleware` блокирует флуд запросами с настраиваемой задержкой (`RATE_LIMIT_DELAY`).
   - `DebounceMiddleware` защищает от расхода квот LLM при отправке пользователем серии сообщений частями.

---

## 5. Регламент аварийного восстановления (Disaster Recovery Runbook)

### 5.1. Метрики непрерывности сервиса
- **RTO (Recovery Time Objective)**: **< 5 минут** (время поднятия из архива на резервном инстансе).
- **RPO (Recovery Point Objective)**: **< 1 час** (максимальный объем потерь данных при сбое с учетом суточного бэкапа и логов).

### 5.2. Сценарий 1: Сбой контейнера или зависание
```bash
# Проверка состояния
docker compose ps

# Перезапуск сервиса
docker compose restart smart_bot

# Мониторинг логов
docker compose logs -f --tail 50 smart_bot
```

### 5.3. Сценарий 2: Повреждение базы данных или потеря хоста (Полное восстановление)
1. **Шаг 1: Развертывание базовой ОС**:
   Запустить [`deploy/setup-vps.sh`](file:///home/ingvar/Antigravity/smart_bot/deploy/setup-vps.sh) на новом сервере.
2. **Шаг 2: Перенос последнего бэкапа**:
   Скопировать архив `smart_bot_backup_*.tar.gz` на сервер в директорию `/opt/smart_bot/backups/`.
3. **Шаг 3: Выполнение процедуры восстановления**:
   ```bash
   /opt/smart_bot/deploy/restore.sh /opt/smart_bot/backups/smart_bot_backup_YYYYMMDD_HHMMSS.tar.gz
   ```
4. **Шаг 4: Контрольная верификация**:
   - Проверить наличие `storage/audit_log.sqlite3`, `storage/dialog_memory.sqlite3`, `storage/vector_index.json`.
   - Отправить команду `/status` в Telegram боту.
   - Запустить тестовый запрос в чат для проверки ответа RAG.
