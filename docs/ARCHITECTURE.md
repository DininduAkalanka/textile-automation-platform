# Architecture

How the Nandana Textile platform is structured, how data moves through it, and how it is deployed. The diagrams follow the [C4 model](https://c4model.com) (context → containers → components) and are written in [Mermaid](https://mermaid.js.org), so they render on GitHub and are reviewed like code.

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

**Legend** used in the flowcharts: blue = people, dark blue = this system's containers, grey = external services, cylinders = data stores.

---

## 1. System context

Who uses the platform and which outside systems it depends on (C4 level 1).

```mermaid
flowchart TB
    customer(["Customer<br/>shops, orders made-to-measure,<br/>pays, tracks orders"])
    owner(["Shop owner / admin<br/>runs orders, stock, payments,<br/>production and reports"])
    worker(["Tailor / worker<br/>works through production tasks"])

    platform["<b>Nandana Textile platform</b><br/>storefront · back office · worker portal ·<br/>AI assistants"]

    payhere["PayHere<br/>card payments (LKR)"]
    resend["Resend<br/>transactional email"]
    cloudinary["Cloudinary<br/>image storage and delivery"]
    groq["Groq<br/>language model"]
    sms["Notify.lk / Text.lk<br/>SMS (optional)"]
    meta["Meta Graph API<br/>social posting (optional)"]

    customer -->|"browses, orders, pays"| platform
    owner -->|"manages the business"| platform
    worker -->|"updates task progress"| platform
    platform <-->|"checkout · signed payment notification"| payhere
    platform -->|"codes, receipts, alerts"| resend
    platform -->|"stores product and review photos"| cloudinary
    platform -->|"assistant prompts"| groq
    platform -.->|"verification codes"| sms
    platform -.->|"product posts"| meta

    classDef person fill:#dbeafe,stroke:#1d4ed8,color:#0f172a
    classDef system fill:#1e3a8a,stroke:#1e3a8a,color:#ffffff
    classDef external fill:#e5e7eb,stroke:#6b7280,color:#111827
    class customer,owner,worker person
    class platform system
    class payhere,resend,cloudinary,groq,sms,meta external
```

## 2. Containers

The deployable units and how they talk to each other (C4 level 2).

```mermaid
flowchart LR
    browser(["Browser<br/>customers · admin · workers"])

    subgraph platform["Nandana Textile platform"]
        web["<b>Web app</b><br/>Next.js 16 · React 19<br/>storefront, admin, worker portal"]
        api["<b>API</b><br/>NestJS 11 · Prisma<br/>business rules, auth, payments,<br/>stock ledger, production"]
        ai["<b>AI service</b><br/>FastAPI · Python 3.12<br/>assistants, analytics, forecasting"]
        db[("<b>PostgreSQL 16</b><br/>orders, catalogue, stock ledger,<br/>PII-free analytics views")]
    end

    subgraph ext["External services"]
        payhere["PayHere<br/>card payments"]
        cloudinary["Cloudinary<br/>images"]
        resend["Resend<br/>email"]
        groq["Groq<br/>language model"]
    end

    browser -->|"HTTPS"| web
    browser -->|"REST /api/v1 · JWT"| api
    web -->|"/uploads proxy"| api
    api -->|"SQL · read/write"| db
    api -->|"HTTP · X-Internal-Key"| ai
    ai -->|"SQL · read-only role"| db
    ai -->|"HTTPS"| groq
    api <-->|"checkout · signed notify"| payhere
    api -->|"signed upload / delete"| cloudinary
    api -->|"email"| resend

    classDef person fill:#dbeafe,stroke:#1d4ed8,color:#0f172a
    classDef container fill:#1e3a8a,stroke:#1e3a8a,color:#ffffff
    classDef store fill:#1e40af,stroke:#1e3a8a,color:#ffffff
    classDef external fill:#e5e7eb,stroke:#6b7280,color:#111827
    class browser person
    class web,api,ai container
    class db store
    class payhere,cloudinary,resend,groq external
```

| Container | Responsibility | Talks to |
| :--- | :--- | :--- |
| Web app | Pages, client state, SEO metadata; no business rules | API |
| API | The only writer: authentication and roles, catalogue, orders, payments, stock ledger, production, notifications | PostgreSQL, AI service, PayHere, Cloudinary, Resend |
| AI service | Customer and business assistants, analytics, demand forecasts | PostgreSQL (read-only), Groq |
| PostgreSQL | System of record; full-text search; analytics views without personal data | — |

## 3. Deployment

Where each container runs in production.

```mermaid
flowchart LR
    users(["Users"])

    subgraph vercel["Vercel"]
        edge["Edge network and CDN<br/>www.nandanatextile.lk"]
        next["Next.js app"]
    end

    subgraph render["Render"]
        apisvc["API web service<br/>Docker · backend/Dockerfile"]
        aisvc["AI web service<br/>Docker · ai/Dockerfile"]
    end

    subgraph neon["Neon"]
        pg[("PostgreSQL 16<br/>pooled + direct connections")]
    end

    subgraph saas["Managed services"]
        payhere["PayHere"]
        cloudinary["Cloudinary"]
        resend["Resend"]
        groq["Groq"]
    end

    pinger["cron-job.org<br/>keep-alive pings"]

    users --> edge --> next
    users -->|"API calls"| apisvc
    apisvc --> pg
    apisvc --> aisvc
    aisvc --> pg
    apisvc --> payhere
    apisvc --> cloudinary
    apisvc --> resend
    aisvc --> groq
    pinger -.-> apisvc
    pinger -.-> aisvc

    classDef person fill:#dbeafe,stroke:#1d4ed8,color:#0f172a
    classDef infra fill:#1e3a8a,stroke:#1e3a8a,color:#ffffff
    classDef external fill:#e5e7eb,stroke:#6b7280,color:#111827
    class users person
    class edge,next,apisvc,aisvc,pg infra
    class payhere,cloudinary,resend,groq,pinger external
```

- The API applies database migrations (`prisma migrate deploy`) when its container starts.
- Render's free tier sleeps after 15 minutes without traffic; the keep-alive and its hour budget are in the [Runbook, section 7](RUNBOOK.md#7-keeping-the-render-free-services-awake).
- Configuration for every service: [Runbook, section 2](RUNBOOK.md#2-configuration).

## 4. AI service components

Inside the FastAPI service (C4 level 3). Every route except `/` and `/health` requires the internal key; analytics and the business assistant also require the admin role forwarded by the API.

```mermaid
flowchart TB
    api["NestJS API<br/>AI gateway with timeout and fallback"]

    subgraph aisvc["AI service · FastAPI"]
        guard["Internal-key and role guard<br/>main.py"]
        subgraph customer["Customer assistant"]
            retrieval["Full-text retrieval<br/>retrieval.py"]
            chat["Recommendation prompt<br/>chat.py"]
            validate["Validate product IDs,<br/>read real price and stock"]
        end
        subgraph business["Business assistant"]
            planner["Tool selection prompt<br/>business.py"]
            tools["Whitelisted parameterised queries<br/>tools.py"]
            grounding["Number grounding check<br/>grounding.py"]
        end
        subgraph analytics["Analytics"]
            reports["Trending, slow movers, reorder,<br/>best sellers · analytics.py"]
            forecast["Holt-Winters forecast<br/>forecasting.py"]
        end
        llm["LLM client<br/>Groq · OpenAI-compatible · Anthropic"]
    end

    db[("PostgreSQL · read-only role<br/>products, categories, inventory,<br/>ai_sales_facts, ai_inventory_facts")]
    groq["Groq"]

    api -->|"POST /v1/chat/customer"| guard
    api -->|"POST /v1/chat/business"| guard
    api -->|"POST /v1/analytics/*"| guard
    guard --> retrieval --> chat --> validate
    guard --> planner --> tools --> grounding
    guard --> reports
    guard --> forecast
    chat --> llm
    planner --> llm
    llm --> groq
    retrieval --> db
    validate --> db
    tools --> db
    reports --> db
    forecast --> db

    classDef external fill:#e5e7eb,stroke:#6b7280,color:#111827
    classDef store fill:#1e40af,stroke:#1e3a8a,color:#ffffff
    class api,groq external
    class db store
```

Guarantees:

- **The model never invents products.** It may only choose among products retrieved from the catalogue; unknown IDs are dropped and price and stock are read from the database.
- **The model never writes SQL.** It picks from a fixed list of tools; the service runs its own parameterised queries.
- **Answers are checked.** Every number in a business answer is compared with the tool results; an answer with an unsupported number is marked "Unverified".
- **No personal data.** The read-only role cannot read users, orders or payments; analytics use views without personal data.
- **The shop keeps working without AI.** On timeout or error the API falls back to plain catalogue search.

## 5. Data flow diagrams

Classic DFD notation: rectangles are external entities, rounded nodes are processes, cylinders are data stores, and arrows carry the data named on them.

### Level 0: context

```mermaid
flowchart LR
    C["Customer"]
    O["Shop owner"]
    W["Worker"]
    P0(("0<br/>Nandana Textile<br/>platform"))
    PH["PayHere"]
    EM["Resend email"]
    LLM["Groq LLM"]

    C -->|"registration, cart, order,<br/>measurements, chat questions"| P0
    P0 -->|"catalogue, order status,<br/>invoices, assistant answers"| C
    O -->|"products, stock adjustments,<br/>order actions, questions"| P0
    P0 -->|"dashboard, reports, alerts,<br/>business insights"| O
    W -->|"task progress, QC results"| P0
    P0 -->|"assigned tasks, measurements"| W
    P0 -->|"payment request"| PH
    PH -->|"signed payment notification"| P0
    P0 -->|"codes, receipts, alerts"| EM
    P0 -->|"prompt with catalogue facts"| LLM
    LLM -->|"generated reply"| P0

    classDef entity fill:#e5e7eb,stroke:#374151,color:#111827
    classDef process fill:#1e3a8a,stroke:#1e3a8a,color:#ffffff
    class C,O,W,PH,EM,LLM entity
    class P0 process
```

### Level 1: main processes

```mermaid
flowchart TB
    C["Customer"]
    O["Shop owner"]
    W["Worker"]
    PH["PayHere"]
    LLM["Groq LLM"]

    P1(("1<br/>Accounts and<br/>authentication"))
    P2(("2<br/>Catalogue and<br/>stock"))
    P3(("3<br/>Orders"))
    P4(("4<br/>Payments"))
    P5(("5<br/>Production"))
    P6(("6<br/>AI assistance and<br/>analytics"))

    D1[("D1 Users and sessions")]
    D2[("D2 Products and stock ledger")]
    D3[("D3 Orders and items")]
    D4[("D4 Payments and instalments")]
    D5[("D5 Production tasks")]
    D6[("D6 Analytics views, no PII")]

    C -->|"credentials, codes"| P1
    P1 <--> D1
    O -->|"products, adjustments"| P2
    P2 <--> D2
    C -->|"cart, address, measurements"| P3
    P3 -->|"reserve or release stock"| D2
    P3 <--> D3
    P3 -->|"payment request"| P4
    P4 <-->|"checkout, notification"| PH
    P4 <--> D4
    P4 -->|"confirmed order"| P5
    P5 <--> D5
    W -->|"start, complete, QC"| P5
    P5 -->|"completed order"| D3
    C -->|"shopping question"| P6
    O -->|"business question"| P6
    D2 -->|"catalogue, stock"| P6
    D6 -->|"sales facts"| P6
    P6 <--> LLM

    classDef entity fill:#e5e7eb,stroke:#374151,color:#111827
    classDef process fill:#1e3a8a,stroke:#1e3a8a,color:#ffffff
    classDef store fill:#dbeafe,stroke:#1d4ed8,color:#0f172a
    class C,O,W,PH,LLM entity
    class P1,P2,P3,P4,P5,P6 process
    class D1,D2,D3,D4,D5,D6 store
```

## 6. Key sequences

### Checkout with a card payment

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer browser
    participant A as API
    participant DB as PostgreSQL
    participant PH as PayHere
    participant E as Resend

    C->>A: Place order (cart, address, measurements)
    A->>DB: Lock stock rows, write RESERVE movements, create PENDING order
    A-->>C: Order created
    C->>A: Start card payment
    A-->>C: Checkout fields signed with the merchant secret
    C->>PH: Redirect to PayHere checkout
    PH->>A: Server-to-server payment notification
    A->>A: Verify signature and amount, ignore duplicates
    A->>DB: Payment COMPLETED, order CONFIRMED, SALE movements, production tasks
    A->>E: Receipt with invoice, new-order alert to the owner
    PH-->>C: Return to the payment result page
    Note over A,DB: An order left unpaid for 30 minutes is cancelled<br/>automatically and its stock released.
```

### Customer assistant request

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer browser
    participant A as API
    participant AI as AI service
    participant DB as PostgreSQL (read-only)
    participant L as Groq LLM

    C->>A: Chat message
    A->>AI: POST /v1/chat/customer with X-Internal-Key
    AI->>DB: Full-text search for candidate products
    AI->>L: Question with candidate products only
    L-->>AI: Reply and chosen product IDs
    AI->>DB: Drop unknown IDs, read real price and stock
    AI-->>A: Grounded reply with product cards
    A-->>C: Reply
    Note over A,AI: On timeout or error the API answers<br/>with a plain catalogue search instead.
```

## 7. State machines

The API enforces these transitions; the screens only show the actions the server allows.

### Order

```mermaid
stateDiagram-v2
    [*] --> PENDING: order placed
    PENDING --> CONFIRMED: payment confirmed / cash on delivery placed
    PENDING --> CANCELLED: cancelled, or unpaid for 30 minutes
    CONFIRMED --> IN_PRODUCTION: tailoring work starts
    CONFIRMED --> COMPLETED: mark fulfilled (no tailoring work)
    CONFIRMED --> CANCELLED: cancelled before production
    IN_PRODUCTION --> QUALITY_CHECK: garments reach inspection
    QUALITY_CHECK --> IN_PRODUCTION: QC failure, rework
    QUALITY_CHECK --> COMPLETED: every task passes QC
    COMPLETED --> DELIVERED: mark delivered
    DELIVERED --> [*]
    CANCELLED --> [*]
```

### Production task

Each stage moves through Pending → In progress → Done before the task advances. A worker must be assigned before a task can start.

```mermaid
stateDiagram-v2
    [*] --> CUTTING: order confirmed
    CUTTING --> STITCHING: send to next stage
    STITCHING --> FINISHING: send to next stage
    FINISHING --> QUALITY_CHECK: send to next stage
    QUALITY_CHECK --> FINISHING: fail QC (reason required)
    QUALITY_CHECK --> [*]: pass QC
```

## 8. Data model

Core entities only; the full dictionary is in [Database architecture](DATABASE_ARCHITECTURE.md) and the schema in [`backend/prisma/schema.prisma`](../backend/prisma/schema.prisma).

```mermaid
erDiagram
    USER ||--o{ ORDER : places
    USER ||--o{ CUSTOMER_MEASUREMENT : saves
    USER ||--o| WORKER : "is a"
    USER ||--o{ REVIEW : writes
    CATEGORY ||--o{ CATEGORY : contains
    CATEGORY ||--o{ PRODUCT : groups
    PRODUCT ||--|| INVENTORY : "stocked as"
    INVENTORY ||--o{ INVENTORY_MOVEMENT : "changed by"
    PRODUCT ||--o{ ORDER_ITEM : "sold as"
    PRODUCT ||--o{ REVIEW : receives
    ORDER ||--|{ ORDER_ITEM : contains
    ORDER ||--o| PAYMENT : "paid by"
    PAYMENT ||--o{ INSTALLMENT : "split into"
    ORDER ||--o{ ORDER_STATUS_HISTORY : records
    ORDER ||--o{ INVENTORY_MOVEMENT : causes
    ORDER_ITEM ||--o| PRODUCTION_TASK : "made by"
    WORKER ||--o{ PRODUCTION_TASK : "assigned to"
```

- **Stock is a ledger.** `inventory_movements` is append-only (initial, reserve, release, sale, purchase, adjustment, damage); the counts on `inventory` are a cache that `npm run reconcile` checks against it.
- **Payments are idempotent.** PayHere notifications are recorded in `payment_webhook_events`, so a replayed notification cannot confirm an order twice.

## 9. Delivery pipeline

```mermaid
flowchart LR
    dev["Feature branch"] --> pr["Pull request"]
    pr --> ci

    subgraph ci["GitHub Actions CI"]
        be["API: build, unit and<br/>integration tests, reconcile"]
        fe["Web: lint, type check, build"]
        e2e["Cypress and<br/>Playwright smoke"]
    end

    ci -->|"all green"| merge["Merge to main"]
    merge --> vercel["Vercel deploys the web app"]
    merge --> render["Render deploys API and AI service<br/>(migrations on start)"]
    nightly["Nightly schedule"] --> pw["Full Playwright suite"]

    classDef step fill:#1e3a8a,stroke:#1e3a8a,color:#ffffff
    classDef external fill:#e5e7eb,stroke:#6b7280,color:#111827
    class dev,pr,merge step
    class vercel,render,nightly,pw external
```

## 10. Architectural decisions

| Decision | Why |
| :--- | :--- |
| One API is the only writer | Business rules, stock and payments live in one place; other parts cannot bypass them. |
| Separate Python AI service | An LLM call that hangs cannot block checkout or the API's connection pool; Python suits the forecasting libraries. |
| Read-only database role for AI | Even a fully compromised AI service cannot read personal data or change anything. |
| Payment confirmed only by the gateway's signed notification | The browser is untrusted; a customer cannot mark their own order paid. |
| Append-only stock ledger with row locks | Concurrent buyers cannot oversell, and every unit of stock has a recorded history. |
| Managed hosting (Vercel, Render, Neon) | No servers to patch; automatic deploys from `main`. |
| Diagrams as code | Diagrams are reviewed in pull requests and stay in step with the code. |

Design background: documents [04 — System architecture](04_SYSTEM_ARCHITECTURE.md), [08 — AI integration design](08_AI_INTEGRATION_DESIGN.md) and [AI and ML architecture](AI_AND_ML_ARCHITECTURE.md).
