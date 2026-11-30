# Architecture

How the Nandana Textile platform is structured, how data moves through it, and how it is deployed. The diagrams follow the [C4 model](https://c4model.com) (context → containers → components) and classic data flow notation. They are kept as code: the hand-laid-out diagrams come from a drawing script and the others from [Mermaid](https://mermaid.js.org) sources, rendered to images with a fixed style so they look the same everywhere. How to update them: [docs/diagrams/README.md](diagrams/README.md).

Back to the [project README](../README.md). Operations: [Runbook](RUNBOOK.md). Database reference: [Database architecture](DATABASE_ARCHITECTURE.md).

## Contents

1. [System context](#1-system-context)
2. [Containers](#2-containers)
3. [Deployment](#3-deployment)
4. [AI service components](#4-ai-service-components)
5. [Data flow diagrams](#5-data-flow-diagrams)
6. [Key sequences](#6-key-sequences)
7. [State machines](#7-state-machines)
8. [Data model](#8-data-model)
9. [Delivery pipeline](#9-delivery-pipeline)
10. [Architectural decisions](#10-architectural-decisions)

**Colour key** used throughout: light blue = people, dark blue = parts of this system, teal = data stores, grey = external systems.

---

## 1. System context

Who uses the platform and which outside systems it depends on (C4 level 1).

![System context: customers, shop owner and workers use the platform, which depends on PayHere, Resend, Cloudinary, Groq and optional SMS and Meta services](diagrams/01-system-context.png)

<sub>Mermaid source: [`docs/diagrams/src/01-system-context.mmd`](diagrams/src/01-system-context.mmd)</sub>

## 2. Containers

The deployable units and how they talk to each other (C4 level 2).

![Containers: web app, API, AI service and PostgreSQL inside the platform, with external services](diagrams/system-architecture.svg)

<sub>Drawing script: [`docs/diagrams/tools/draw_key_diagrams.py`](diagrams/tools/draw_key_diagrams.py)</sub>

| Container | Responsibility | Talks to |
| :--- | :--- | :--- |
| Web app | Pages, client state, SEO metadata; no business rules | API |
| API | The only writer: authentication and roles, catalogue, orders, payments, stock ledger, production, notifications | PostgreSQL, AI service, PayHere, Cloudinary, Resend |
| AI service | Customer and business assistants, analytics, demand forecasts | PostgreSQL (read-only), Groq |
| PostgreSQL | System of record; full-text search; analytics views without personal data | — |

## 3. Deployment

Where each container runs in production.

![Deployment: Vercel hosts the web app, Render the API and AI service, Neon the database](diagrams/deployment.svg)

<sub>Drawing script: [`docs/diagrams/tools/draw_key_diagrams.py`](diagrams/tools/draw_key_diagrams.py)</sub>

- The API applies database migrations (`prisma migrate deploy`) when its container starts.
- Render's free tier sleeps after 15 minutes without traffic; the keep-alive and its hour budget are in the [Runbook, section 7](RUNBOOK.md#7-keeping-the-render-free-services-awake).
- Configuration for every service: [Runbook, section 2](RUNBOOK.md#2-configuration).

## 4. AI service components

Inside the FastAPI service (C4 level 3). Every route except `/` and `/health` requires the internal key; analytics and the business assistant also require the admin role forwarded by the API.

![AI service components: guard, customer assistant, business assistant, analytics and LLM client](diagrams/ai-service-architecture.svg)

<sub>Drawing script: [`docs/diagrams/tools/draw_key_diagrams.py`](diagrams/tools/draw_key_diagrams.py)</sub>

Guarantees:

- **The model never invents products.** It may only choose among products retrieved from the catalogue; unknown IDs are dropped and price and stock are read from the database.
- **The model never writes SQL.** It picks from a fixed list of tools; the service runs its own parameterised queries.
- **Answers are checked.** Every number in a business answer is compared with the tool results; an answer with an unsupported number is marked "Unverified".
- **No personal data.** The read-only role cannot read users, orders or payments; analytics use views without personal data.
- **The shop keeps working without AI.** On timeout or error the API falls back to plain catalogue search.

## 5. Data flow diagrams

Gane & Sarson notation: rounded boxes with a number are processes, open-ended boxes with an ID are data stores, grey boxes are external entities, and each arrow is one data flow in the direction shown.

### Level 0: context

![Level 0 data flow diagram: data flows between the platform and six external entities](diagrams/dfd-level-0.svg)

<sub>Drawing script: [`docs/diagrams/tools/draw_key_diagrams.py`](diagrams/tools/draw_key_diagrams.py)</sub>

### Level 1: main processes

![Level 1 data flow diagram: six processes, six data stores and their flows](diagrams/dfd-level-1.svg)

<sub>Drawing script: [`docs/diagrams/tools/draw_key_diagrams.py`](diagrams/tools/draw_key_diagrams.py)</sub>

## 6. Key sequences

### Checkout with a card payment

![Sequence of a card checkout through PayHere](diagrams/07-sequence-checkout.png)

<sub>Mermaid source: [`docs/diagrams/src/07-sequence-checkout.mmd`](diagrams/src/07-sequence-checkout.mmd)</sub>

### Customer assistant request

![Sequence of a customer assistant request](diagrams/08-sequence-assistant.png)

<sub>Mermaid source: [`docs/diagrams/src/08-sequence-assistant.mmd`](diagrams/src/08-sequence-assistant.mmd)</sub>

## 7. State machines

The API enforces these transitions; the screens only show the actions the server allows.

### Order

![Order state machine](diagrams/09-state-order.png)

<sub>Mermaid source: [`docs/diagrams/src/09-state-order.mmd`](diagrams/src/09-state-order.mmd)</sub>

### Production task

Each stage moves through Pending → In progress → Done before the task advances. A worker must be assigned before a task can start.

![Production task stages](diagrams/10-state-production.png)

<sub>Mermaid source: [`docs/diagrams/src/10-state-production.mmd`](diagrams/src/10-state-production.mmd)</sub>

## 8. Data model

Core entities only; the full dictionary is in [Database architecture](DATABASE_ARCHITECTURE.md) and the schema in [`backend/prisma/schema.prisma`](../backend/prisma/schema.prisma).

![Core entity-relationship model](diagrams/11-data-model.png)

<sub>Mermaid source: [`docs/diagrams/src/11-data-model.mmd`](diagrams/src/11-data-model.mmd)</sub>

- **Stock is a ledger.** `inventory_movements` is append-only (initial, reserve, release, sale, purchase, adjustment, damage); the counts on `inventory` are a cache that `npm run reconcile` checks against it.
- **Payments are idempotent.** PayHere notifications are recorded in `payment_webhook_events`, so a replayed notification cannot confirm an order twice.

## 9. Delivery pipeline

![Delivery pipeline from pull request to deployment](diagrams/delivery-pipeline.svg)

<sub>Drawing script: [`docs/diagrams/tools/draw_key_diagrams.py`](diagrams/tools/draw_key_diagrams.py)</sub>

## 10. Architectural decisions

| Decision | Why |
| :--- | :--- |
| One API is the only writer | Business rules, stock and payments live in one place; other parts cannot bypass them. |
| Separate Python AI service | An LLM call that hangs cannot block checkout or the API's connection pool; Python suits the forecasting libraries. |
| Read-only database role for AI | Even a fully compromised AI service cannot read personal data or change anything. |
| Payment confirmed only by the gateway's signed notification | The browser is untrusted; a customer cannot mark their own order paid. |
| Append-only stock ledger with row locks | Concurrent buyers cannot oversell, and every unit of stock has a recorded history. |
| Managed hosting (Vercel, Render, Neon) | No servers to patch; automatic deploys from `main`. |
| Diagrams as code, rendered to images | Sources are reviewed in pull requests; the committed images look identical on every device. |

Design background: documents [04 — System architecture](04_SYSTEM_ARCHITECTURE.md), [08 — AI integration design](08_AI_INTEGRATION_DESIGN.md) and [AI and ML architecture](AI_AND_ML_ARCHITECTURE.md).
