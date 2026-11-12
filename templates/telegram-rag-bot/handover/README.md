# Smart Bot — Enterprise B2B Handover Package («Не голый проект»)
## Финальный пакет сдачи-приемки и передачи программного комплекса

**Продукт**: Автономный мультимодальный Telegram-ассистент с Wiki-first RAG
**Версия релиза**: `v1.0.0-golden`
**Ведущий архитектор**: Ingvar Kraemer (Lead AI Systems Architect & Certified DevSecOps / Cybersecurity Specialist)
**Репозиторий проекта**: [`/home/ingvar/Antigravity/smart_bot`](file:///home/ingvar/Antigravity/smart_bot)

---

## 1. Концепция передачи программного обеспечения

В соответствии с корпоративным стандартом **«Не голый проект» (B2B Turnkey Handover)** программный комплекс передается не в виде разрозненного исходного кода, а как завершенная промышленная система под ключ.

Пакет включает 4 взаимосвязанных контура сдачи-приемки:

```
┌────────────────────────────────────────────────────────────────────────┐
│                   ENTERPRISE B2B HANDOVER PACKAGE                      │
├────────────────────┬────────────────────┬──────────────────────────────┤
│ 1. LEGAL CONTOUR   │ 2. TECHNICAL & DR  │ 3. USER & ADMIN   │ 4. SLA   │
│ - Договор & NDA    │ - Архитектура      │ - Панель /admin   │ - 30 дн. │
│ - Отчуждение прав  │ - Zero-Trust VPS   │ - Управление Wiki │ - Матрица│
│ - 152-ФЗ аудит     │ - Disaster Recovery│ - Мультимодальность P1-P4    │
│ - ЭДО (Диадок)     │ - Регламент бэкапов│ - Протокол ключей │ - Ретейнер│
└────────────────────┴────────────────────┴───────────────────┴──────────┘
```

---

## 2. Навигация по контурам сдачи-приемки

| Контур | Документ | Основное содержание |
|---|---|---|
| **Контур 1: Юридический** | [**`01_LEGAL_CONTOUR.md`**](file:///home/ingvar/Antigravity/smart_bot/handover/01_LEGAL_CONTOUR.md) | Реестр договоров, NDA, 100% отчуждение прав на код, соответствие 152-ФЗ РФ, лицензионная чистота зависимостей. |
| **Контур 2: Технический** | [**`02_TECHNICAL_CONTOUR.md`**](file:///home/ingvar/Antigravity/smart_bot/handover/02_TECHNICAL_CONTOUR.md) | Архитектура компонентов, защита от OWASP Path Traversal, сайзинг VPS, RTO (<5 мин) и RPO (<1 час), Disaster Recovery. |
| **Контур 3: Эксплуатационный** | [**`03_ADMIN_USER_CONTOUR.md`**](file:///home/ingvar/Antigravity/smart_bot/handover/03_ADMIN_USER_CONTOUR.md) | Инструкция к командам `/admin`, `/docs`, Drag-and-Drop загрузке статей, Wiki-first форматированию H2/H3, передаче ключей. |
| **Контур 4: Гарантия & SLA** | [**`04_WARRANTY_AND_SLA_CONTOUR.md`**](file:///home/ingvar/Antigravity/smart_bot/handover/04_WARRANTY_AND_SLA_CONTOUR.md) | 30 дней безусловной гарантии, SLA-матрица реакции на инциденты P1–P4, границы ответственности и пакеты ретейнера. |
| **Развертывание на VPS** | [**`VPS_DEPLOYMENT_GUIDE.md`**](file:///home/ingvar/Antigravity/smart_bot/deploy/VPS_DEPLOYMENT_GUIDE.md) | Пошаговый запуск на Ubuntu/Debian через Docker Compose и Cloudflare Zero-Trust Tunnel. |

---

## 3. Чек-лист готовности к промышленной эксплуатации (DoD)

- [x] **Архитектура**: Wiki-first RAG с парсингом H2/H3 заголовков и скользящим окном памяти диалогов на 10 реплик.
- [x] **Мультимодальность**: Выделение речи (Speech-Only STT) из голосовых и видеосообщений без визуального шума.
- [x] **Безопасность**: Защита от Path Traversal, санитизация имен файлов, запуск в Docker от UID 1000 (`appuser`), маскирование секретов `SecretStr`.
- [x] **Интернационализация**: 100% паритет интерфейса на 6 языках (`en`, `de`, `fr`, `fi`, `ru`, `ka`).
- [x] **Тестирование**: 20 из 20 автоматических тестов `pytest` успешно пройдены.
- [x] **Инфраструктура**: Zero-Trust UFW скрипт, автоматические бэкапы с SHA256 и ротацией 14 дней, systemd unit.
- [x] **Контейнеризация**: Контейнер запущен и функционирует в статусе `healthy`.

---

## 4. Протокол сдачи проекта

Проект считается переданным Заказчику в промышленную эксплуатацию после выполнения следующих шагов:
1. Подписание Сторонами Акта сдачи-приемки в системе ЭДО.
2. Передача учетных данных и ключей доступа по [Протоколу безопасной передачи](file:///home/ingvar/Antigravity/smart_bot/handover/03_ADMIN_USER_CONTOUR.md#4-протокол-безопасной-передачи-учетных-данных-credential-handover-protocol).
3. Активация 30-дневного гарантийного обслуживания по [Регламенту SLA](file:///home/ingvar/Antigravity/smart_bot/handover/04_WARRANTY_AND_SLA_CONTOUR.md).

**Ведущий инженер / Архитектор системы**:
*Ingvar Kraemer*
*Lead Automation Engineer & Senior AI Systems Architect*
*Certified Cybersecurity Specialist 2.0 (Skillbox SKB0331655)*
