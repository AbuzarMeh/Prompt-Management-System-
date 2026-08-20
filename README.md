# Prompt Management System

A two-service Spring Boot microservice system for creating, managing, and reviewing AI prompts — secured with JWT, backed by cloud file storage and caching, with scheduled/async background work, paginated APIs, and a React frontend.

---

## Architecture

```mermaid# Prompt Management System

A four-service microservice system for creating, managing, reviewing, and analyzing AI prompts — secured with JWT, backed by cloud file storage and caching, with scheduled/async background work, paginated APIs, applied ML (semantic search and review-sentiment checks via the Hugging Face Inference API), and a React frontend.

---

## Architecture

```mermaid
%%{init: {
  'theme': 'base',
  'themeVariables': {
    'background': '#ffffff',
    'primaryColor': '#fff4ea',
    'primaryTextColor': '#3a2f28',
    'primaryBorderColor': '#e8a26b',
    'secondaryColor': '#eaf4ff',
    'secondaryBorderColor': '#7fb3e0',
    'tertiaryColor': '#fdf6e3',
    'tertiaryBorderColor': '#e0c26b',
    'lineColor': '#8a8378',
    'fontFamily': 'Segoe UI, Helvetica, Arial, sans-serif'
  }
}}%%
flowchart TB
    subgraph Client
        FE["React Frontend<br/>Vite · localhost:5173"]
    end

    subgraph PS["prompt-service · localhost:8000"]
        PSAuth["POST /api/auth/login<br/>(issues JWT)"]
        PSApi["/api/prompts<br/>CRUD + pagination"]
        PSCache["Spring Cache<br/>(Redis)"]
        PSDb[("SQLite<br/>prompt_manager.db")]
    end

    subgraph RS["prompt-review-service · localhost:8001"]
        RSApi["/api/reviews<br/>CRUD + pagination"]
        RSDigest["@Scheduled digest job<br/>GET /api/reviews/digest/latest"]
        RSAsync["@Async notification<br/>notifications.log"]
        RSFiles[("JSON file storage<br/>/reviews/*.json")]
    end

    subgraph AS["analytics-service · localhost:8002"]
        ASApi["/api/analytics/*<br/>5 read-only endpoints"]
        ASScheduler["APScheduler<br/>background refresh"]
        ASSnapshot[("In-memory snapshot<br/>SnapshotStore")]
    end

    subgraph MLS["ml-service · localhost:8003"]
        MLApi["/api/ml/search<br/>/api/ml/prompts/{id}/similar<br/>/api/ml/review-quality"]
        MLScheduler["APScheduler<br/>incremental refresh"]
        MLVectorStore[("In-memory<br/>VectorStore")]
        MLReviewStore[("In-memory<br/>ReviewStore")]
    end

    Cloudinary[("Cloudinary<br/>attachment storage")]
    HF[("Hugging Face<br/>Inference API<br/>(external)")]

    FE -- "Bearer JWT on every request" --> PSAuth
    FE -- "Bearer JWT on every request" --> PSApi
    FE -- "Bearer JWT on every request" --> RSApi
    FE -- "Bearer JWT on every request" --> RSDigest
    FE -- "Bearer JWT on every request" --> ASApi
    FE -- "Bearer JWT on every request" --> MLApi

    PSApi --> PSCache --> PSDb
    PSApi -- "upload / delete attachment" --> Cloudinary

    RSApi --> RSFiles
    RSApi -- "GET /api/prompts/{id}<br/>(validates + snapshots, hits cache)" --> PSApi
    RSDigest --> RSFiles
    RSAsync --> RSFiles

    ASScheduler -- "GET /api/prompts (paginated)" --> PSApi
    ASScheduler -- "GET /api/reviews (paginated)" --> RSApi
    ASScheduler --> ASSnapshot
    ASApi --> ASSnapshot

    MLScheduler -- "GET /api/prompts (paginated)" --> PSApi
    MLScheduler -- "GET /api/reviews (paginated)" --> RSApi
    MLScheduler -- "embeddings" --> HF
    MLScheduler -- "sentiment" --> HF
    MLScheduler --> MLVectorStore
    MLScheduler --> MLReviewStore
    MLApi --> MLVectorStore
    MLApi --> MLReviewStore
    MLApi -- "fresh query embedding" --> HF
```

All four services are fully independent — no shared database, no shared codebase, communication only over HTTP. `analytics-service` and `ml-service` each log in once at startup using their own credentials (same login endpoint as the frontend, same shared JWT secret — see Known Limitations), page through prompts and reviews on a schedule, and keep their own in-memory state. `ml-service` additionally calls the external Hugging Face Inference API for embeddings (semantic search) and sentiment classification (review quality check) — it never reads `analytics-service`'s snapshot or either Java service's storage directly.

| Service | Port | Storage | Stack |
|---|---|---|---|
| `prompt-service` | `8000` | SQLite (`prompt_manager.db`) + Redis cache | Java 21 / Spring Boot 3.1.0 |
| `prompt-review-service` | `8001` | Flat JSON files (`/reviews/`) | Java 17 / Spring Boot 3.3.5 |
| `analytics-service` | `8002` | In-memory snapshot (no database) | Python 3.11+ / FastAPI |
| `ml-service` | `8003` | In-memory vector store + review-sentiment store (no database) | Python 3.11+ / FastAPI |
| `frontend` | `5173` (dev) | — (calls all four services directly) | React 19 / Vite |

---

## What's in this system

| Capability | Where | Notes |
|---|---|---|
| **JWT authentication** | Both services | Shared secret, single login account, `Authorization: Bearer <token>` required on everything except `/api/auth/login` and health/docs endpoints |
| **Cloud file attachments** | `prompt-service` | One attachment per prompt via Cloudinary, with content-type allow-listing and upload-size limits |
| **Caching** | `prompt-service` | Redis-backed `@Cacheable`/`@CachePut`/`@CacheEvict` on the single-prompt lookup |
| **Scheduled digest** | `prompt-review-service` | Recurring job computing total reviews, average score, and top-rated prompt |
| **Async notifications** | `prompt-review-service` | Review creation triggers a background notification without blocking the HTTP response |
| **Pagination, sorting, filtering** | Both services | `page`/`size`/`sortBy`/`direction` plus resource-specific filters (`tag`, `promptId`) |
| **CORS** | Both services | Configured to allow the frontend's cross-origin requests, origin(s) driven by an env var |
| **Semantic search** | `ml-service` | Embeds prompt content via Hugging Face, ranks by cosine similarity — finds prompts by meaning, not exact keywords |
| **Review quality check** | `ml-service` | Sentiment-checks review feedback text against its numeric score, flags high-confidence disagreements |
| **Incremental ML refresh** | `ml-service` | Only re-embeds/re-scores items that are new or changed since last refresh — avoids burning free-tier rate limits |
| **React frontend** | `frontend/` | Login, prompt library with pagination/sort/filter, attachment management, review submission, live digest strip |

---

## Initial Setup Guide

### 1. Prerequisites

- **JDK**: JDK 17 or JDK 21 (`prompt-service` uses JDK 21; `prompt-review-service` uses JDK 17). Ensure `JAVA_HOME` points to the right one when building each service.
- **Node.js 20+** (for the frontend)
- **Maven** (optional — both services bundle the Maven Wrapper, `mvnw`/`mvnw.cmd`)
- **A Cloudinary account** (free tier) — needed for attachment uploads in `prompt-service`
- **A Redis instance** (free tier works, e.g. Upstash/Redis Cloud) — needed for `prompt-service`'s cache
- **A Hugging Face account and access token** (free tier, no credit card required) — needed for `ml-service`'s embeddings and sentiment calls. The token must have the **"Make calls to Inference Providers"** permission (a plain Read token is not enough — either a fine-grained token with that scope checked, or a Write token, which includes it by default).
- **HTTP client**: cURL, Postman, or the built-in Swagger UI

### 2. IDE Setup & Lombok Annotation Processing

This repo uses **Lombok**. To avoid IDE errors like "Cannot find symbol builder()":

**IntelliJ IDEA**: Settings → Build, Execution, Deployment → Compiler → Annotation Processors → check **"Enable annotation processing"**.

**VS Code**: install the **Extension Pack for Java** and **Lombok Annotations Support for VS Code**.

### 3. Environment configuration

Neither service commits a real `.env` — copy each `.env.example` and fill in your own values:

```bash
cp prompt-service/.env.example prompt-service/.env
cp prompt-review-service/.env.example prompt-review-service/.env
cp analytics-service/.env.example analytics-service/.env
cp ml-service/.env.example ml-service/.env
cp frontend/.env.example frontend/.env
```

#### `prompt-service/.env`

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Shared HS256 signing key — **must match** `prompt-review-service`'s value |
| `JWT_EXPIRATION_MS` | How long an issued token stays valid |
| `AUTH_USERNAME` / `AUTH_PASSWORD` | The single login account's credentials |
| `CLOUDINARY_CLOUD_NAME` / `CLOUDINARY_API_KEY` / `CLOUDINARY_API_SECRET` | Cloudinary account credentials |
| `MAX_ATTACHMENT_FILE_SIZE` / `MAX_ATTACHMENT_REQUEST_SIZE` | Spring's multipart size limits (e.g. `5MB`) |
| `REDIS_HOST` / `REDIS_PORT` (and any auth vars your Redis provider requires) | Cache connection |
| `CORS_ALLOWED_ORIGINS` | Comma-separated list of origins allowed to call this API (e.g. `http://localhost:5173`) |

#### `prompt-review-service/.env`

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Must be **identical** to `prompt-service`'s value |
| `DIGEST_INTERVAL_MS` | How often the scheduled digest job runs |
| `NOTIFICATION_EXECUTOR_CORE_POOL_SIZE` / `_MAX_POOL_SIZE` / `_QUEUE_CAPACITY` / `_THREAD_NAME_PREFIX` | Dedicated thread pool for async notifications |
| `CORS_ALLOWED_ORIGINS` | Same purpose as above, for this service |

#### `frontend/.env`

| Variable | Purpose |
|---|---|
| `VITE_PROMPT_SERVICE_URL` | Base URL for `prompt-service` (default `http://localhost:8000`) |
| `VITE_REVIEW_SERVICE_URL` | Base URL for `prompt-review-service` (default `http://localhost:8001`) |

> **`JWT_SECRET` must be the exact same value in both backend `.env` files** — this is what lets a token issued by `prompt-service` be trusted by `prompt-review-service` without either one storing a session.

#### `analytics-service/.env`

Copy `analytics-service/.env.example` and fill in your values:

```bash
cp analytics-service/.env.example analytics-service/.env
```

| Variable | Purpose |
|---|---|
| `ANALYTICS_SERVICE_PORT` | Port analytics-service runs on (default `8002`) |
| `JWT_SECRET` | **Must be identical** to `prompt-service` and `prompt-review-service` — analytics-service verifies incoming tokens with the same key |
| `PROMPT_SERVICE_URL` | Base URL for prompt-service (default `http://localhost:8000`) |
| `REVIEW_SERVICE_URL` | Base URL for prompt-review-service (default `http://localhost:8001`) |
| `ANALYTICS_SERVICE_USERNAME` / `ANALYTICS_SERVICE_PASSWORD` | Credentials analytics-service uses to log in and call the other two services — see Known Limitations |
| `ANALYTICS_REFRESH_INTERVAL_SEC` | How often the background refresh recomputes the snapshot (default `300`) |
| `CORS_ALLOWED_ORIGINS` | Comma-separated origins allowed to call analytics-service (e.g. `http://localhost:5173`) |

> **`JWT_SECRET` must be the exact same value across all three backend `.env` files.** analytics-service verifies tokens using PyJWT with the same base64-decoded key that the Java services use via JJWT's `Decoders.BASE64.decode()` — confirmed and matched during implementation.

#### `ml-service/.env`

```bash
cp ml-service/.env.example ml-service/.env
```

| Variable | Purpose |
|---|---|
| `ML_SERVICE_PORT` | Port ml-service runs on (default `8003`) |
| `JWT_SECRET` | **Must be identical** to the other three services |
| `PROMPT_SERVICE_URL` | Base URL for prompt-service (default `http://localhost:8000`) |
| `REVIEW_SERVICE_URL` | Base URL for prompt-review-service (default `http://localhost:8001`) |
| `ML_SERVICE_USERNAME` / `ML_SERVICE_PASSWORD` | Credentials ml-service uses to log in and call the other two services — same shared account as `analytics-service`, see Known Limitations |
| `HUGGINGFACE_API_TOKEN` | Your Hugging Face access token — must have "Make calls to Inference Providers" permission |
| `HF_EMBEDDING_MODEL` | Model id for semantic search embeddings (default `sentence-transformers/all-MiniLM-L6-v2`) |
| `HF_SENTIMENT_MODEL` | Model id for the review sentiment check (default `cardiffnlp/twitter-roberta-base-sentiment-latest` — see Known Limitations for why this differs from the originally specified model) |
| `ML_REFRESH_INTERVAL_SEC` | How often the incremental refresh runs (default `300`) |
| `SENTIMENT_CONFIDENCE_THRESHOLD` | Minimum model confidence required before a score/sentiment disagreement is flagged (default `0.85`) |
| `CORS_ALLOWED_ORIGINS` | Comma-separated origins allowed to call ml-service |

> **`JWT_SECRET` must be the exact same value across all four backend `.env` files.**

### 4. Build

```bash
cd prompt-service && ./mvnw clean install -DskipTests && cd ..
cd prompt-review-service && ./mvnw clean install -DskipTests && cd ..
cd frontend && npm install && cd ..
```
(On Windows, use `mvnw.cmd` instead of `./mvnw`.)

```bash
cd analytics-service && python -m venv venv
```
```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
```bash
# macOS / Linux
source venv/bin/activate
pip install -r requirements.txt
```

```bash
cd ml-service && python -m venv venv
```
```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
```bash
# macOS / Linux
source venv/bin/activate
pip install -r requirements.txt
```

### 5. Run — start in this order

`analytics-service` and `ml-service` both log in to `prompt-service` at startup — so `prompt-service` must be up first. `review-service` must also be up before either one's first scheduled refresh runs, or the refresh will partially fail (prompt data will load, review data won't).

```bash
cd prompt-service && ./mvnw spring-boot:run        # http://localhost:8000
```
```bash
cd prompt-review-service && ./mvnw spring-boot:run # http://localhost:8001
```
```bash
cd analytics-service
# activate venv first (see Build above), then:
uvicorn app.main:app --port 8002                   # http://localhost:8002
```
```bash
cd ml-service
# activate venv first (see Build above), then:
uvicorn app.main:app --port 8003                   # http://localhost:8003
```
```bash
cd frontend && npm run dev                          # http://localhost:5173
```

Open the frontend, log in, and use the **Analytics** tab to view the dashboard. Analytics data refreshes on the interval set by `ANALYTICS_REFRESH_INTERVAL_SEC` — the first refresh runs immediately at startup so data is available from the moment the service starts. `ml-service`'s embeddings and review-sentiment data refresh the same way, on `ML_REFRESH_INTERVAL_SEC`, also computed immediately at startup — see `GET /docs` on `ml-service` (interactive Swagger-equivalent for FastAPI) to try the ML endpoints directly.

---

## Swagger UI

| Service | Swagger UI | OpenAPI JSON |
|---|---|---|
| prompt-service | http://localhost:8000/swagger-ui.html | http://localhost:8000/v3/api-docs |
| prompt-review-service | http://localhost:8001/swagger-ui.html | http://localhost:8001/api-docs |

---

## API Reference

All endpoints below (except login and health checks) require `Authorization: Bearer <token>`, obtained from `POST /api/auth/login`.

## Analytics API — `analytics-service` — `/api/analytics`

All endpoints require `Authorization: Bearer <token>` (same token issued by `prompt-service`'s `/api/auth/login`). The health check at `GET /health` is unauthenticated.

| Endpoint | Returns |
|---|---|
| `GET /api/analytics/overview` | Total prompts, total reviews, overall average score, prompts with attachment, most used tag, last refresh timestamp |
| `GET /api/analytics/trends?interval=day\|week&days=30` | Prompts created and reviews submitted bucketed by day or week over the requested window, zero-filled |
| `GET /api/analytics/tags` | Per tag: prompt count and average review score, sorted by score descending. Tags with no reviews show `null` score |
| `GET /api/analytics/leaderboard` | Top 5 reviewers by review count; top and bottom 5 prompts by average score (≥2 reviews required — threshold stated in response) |
| `GET /api/analytics/correlation` | Pearson correlation between prompt content length and average score, with sample size and plain-language caveat. Returns `null` if sample size < 3 |
| `GET /health` | `{"status": "UP"}` — unauthenticated |

**Notes on trends endpoint:**
- `interval=week` buckets use Sunday as the week-ending day (pandas `W-SUN` convention).
- A small `days` value with `interval=week` may return zero or few buckets if no Sunday falls in the window — documented behavior, not a bug.
- All endpoints read from an in-memory snapshot refreshed on a schedule, not live from the other services on every request.

## ML API — `ml-service` — `/api/ml`

All endpoints require `Authorization: Bearer <token>` (same token issued by `prompt-service`'s `/api/auth/login`). The health check at `GET /health` is unauthenticated.

| Endpoint | Returns |
|---|---|
| `GET /api/ml/search?q=&top_k=5` | Embeds the query text fresh, ranks all stored prompt vectors by cosine similarity, highest first — includes the raw similarity score with each result |
| `GET /api/ml/prompts/{id}/similar?top_k=5` | Same idea, but uses an existing prompt's already-stored vector as the query — no fresh Hugging Face call needed. Excludes the prompt itself from its own results |
| `GET /api/ml/review-quality` | Every review with non-empty feedback, its sentiment label, confidence, whether it was flagged, and a plain-language reason when it was. Flagged reviews sorted first |
| `GET /health` | `{"status": "UP"}` — unauthenticated |

**Score → expected sentiment mapping** (reviews are scored 1–5):
- **4–5** → expected positive
- **1–2** → expected negative
- **3** → no expectation — never flaggable. A middling score isn't clearly supposed to lean either way, so forcing a comparison would manufacture a disagreement that isn't really there.
- A model read of **neutral** is treated as agreement with either direction, never a contradiction.
- A review is only flagged when the model disagrees with the expected direction **and** its confidence is at or above `SENTIMENT_CONFIDENCE_THRESHOLD` (default `0.85`). A low-confidence disagreement is weak evidence and isn't flagged the same way a high-confidence one is. Full worked examples with real data are in `ml-service/ML_FINDINGS.md`.

**Incremental refresh, not full recompute:** on a schedule (`ML_REFRESH_INTERVAL_SEC`), ml-service re-embeds only prompts that are new or whose `updatedAt` has changed since last embedded, and re-scores only reviews whose feedback text has changed (reviews have no `updatedAt` field, so feedback-text equality is used instead). Everything else is reused from the in-memory store without calling Hugging Face again. If the API is rate-limited or unreachable partway through a cycle, whatever was already computed is kept, the rest is logged as skipped, and it's picked up on the next scheduled run rather than failing the whole cycle. Both stores are in-memory only and reset on service restart — the first cycle after any restart re-embeds/re-scores everything from scratch, which is expected, not a caching bug.

**Model substitution:** the Week 4 spec suggested `distilbert-base-uncased-finetuned-sst-2-english` for sentiment. As of implementation (August 2026) that model returns `400 Bad Request: Model not supported by provider hf-inference` — no longer served on the free `hf-inference` provider. Substituted `cardiffnlp/twitter-roberta-base-sentiment-latest`, a comparably small (~125M parameter) model confirmed working on the free tier, configurable via `HF_SENTIMENT_MODEL`. It also returns 3-way labels (positive/neutral/negative) rather than a forced binary choice, which is what makes the "neutral = no flag" rule above possible. The embedding model, `sentence-transformers/all-MiniLM-L6-v2`, was confirmed working as originally specified.

### Authentication — `prompt-service`

```
POST /api/auth/login
```
```json
{ "username": "admin", "password": "yourpassword" }
```
**Response:** `200 OK` → `{ "token": "<jwt>" }`. **401** on bad credentials.

### Prompts — `prompt-service` — `/api/prompts`

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/prompts` | Create a prompt |
| `GET` | `/api/prompts/{id}` | Get one prompt — **cached** |
| `GET` | `/api/prompts` | Paginated list — see below |
| `PUT` | `/api/prompts/{id}` | Full update |
| `PATCH` | `/api/prompts/{id}` | Partial update |
| `DELETE` | `/api/prompts/{id}` | Delete |
| `GET` | `/api/prompts/{id}/exists` | `{ "exists": true }` |
| `POST` | `/api/prompts/{id}/attachment` | Multipart file upload → Cloudinary |
| `DELETE` | `/api/prompts/{id}/attachment` | Remove the attachment |

**Pagination / sorting / filtering:**
```
GET /api/prompts?page=0&size=10&sortBy=name&direction=desc&tag=writing
```
- Defaults: `page=0`, `size=10` — applied automatically if omitted.
- `sortBy` accepts any real `Prompt` field (e.g. `name`, `createdAt`, `modelTarget`).
- `tag` filters by tag, same as Week 1.
- **Response shape:**
```json
{
  "content": [ /* prompts for this page */ ],
  "totalElements": 42,
  "totalPages": 5,
  "currentPage": 0,
  "pageSize": 10
}
```

**Attachment upload:** accepts images (`jpeg/png/gif/webp`) and common docs (`pdf/txt/doc/docx`). Returns `400` for missing/unsupported files, `404` if the prompt doesn't exist, and `502`/`503` if Cloudinary itself is unreachable.

### Reviews — `prompt-review-service` — `/api/reviews`

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/reviews` | Create a review — triggers an async notification |
| `GET` | `/api/reviews` | Paginated list — see below |
| `GET` | `/api/reviews/{id}` | Get one review |
| `GET` | `/api/reviews/{promptId}/summary` | Total/average/feedback for one prompt |
| `GET` | `/api/reviews/digest/latest` | Latest computed digest (`204` if the job hasn't run yet) |

```
GET /api/reviews?page=0&size=10&sortBy=score&direction=desc&promptId=<uuid>
```
Same response shape as the prompts endpoint (`content`/`totalElements`/`totalPages`/`currentPage`/`pageSize`). `promptId` filters to one prompt's reviews, same as Week 1.

**Digest response:**
```json
{
  "totalReviews": 12,
  "averageScore": 4.3,
  "highestScoringPromptId": "030bd797-...",
  "generatedAt": "2026-07-29T10:00:00"
}
```

---

## Data Models

### Prompt (`prompt-service`)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Auto-generated |
| `name` | String | Required |
| `description` | String | Optional |
| `content` | String | Required |
| `tags` | String | Comma-separated |
| `modelTarget` | String | e.g. `gpt-4o-mini` |
| `attachmentUrl` | String | Nullable — Cloudinary secure URL |
| `attachmentPublicId` | String | Nullable — Cloudinary's internal id, needed to delete the file |
| `createdAt` / `updatedAt` | ISO-8601 datetime | Auto-set |

### Review (`prompt-review-service`)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Auto-generated |
| `promptId` | UUID | Must exist in `prompt-service` |
| `promptSnapshot` | String | Copy of the prompt's content at review time |
| `reviewerName` | String | |
| `score` | Integer | 1–5 |
| `feedback` | String | |
| `reviewedAt` | ISO-8601 datetime | Auto-set |

---

## Error Responses

```json
{
  "timestamp": "2026-07-15T09:43:25.387",
  "status": 404,
  "error": "Not Found",
  "message": "Prompt not found with id: ...",
  "path": "/api/prompts/...",
  "validationErrors": null
}
```

| Status | Cause |
|---|---|
| `400` | Validation failed, unsupported attachment type, or malformed request |
| `401` | Missing, invalid, or expired JWT |
| `404` | Prompt or review not found |
| `502` / `503` | Cloudinary (or, for review-service, prompt-service) unreachable |
| `500` | Unhandled server error |

---
## Insights

See `analytics-service/INSIGHTS.md` for three findings from the system's own test data, including an honest assessment of what the data is too thin to conclude. The short version: with 11 prompts and 7 reviews, no statistically meaningful findings are possible — the write-up says so explicitly rather than dressing up a small sample as a trend.

See `ml-service/ML_FINDINGS.md` for the Week 4 equivalent: a genuinely good semantic search result, a genuinely weak/wrong one, and a real flagged review, all with actual scores and text from the project's own test data — including an honest note that the dataset is small enough to be illustrative, not statistically conclusive.

## Project Structure

```
prompt-service-p2/
├── analytics-service/                     # Analytics, Python / FastAPI
│   ├── app/
│   │   ├── main.py                        # FastAPI app, lifespan, CORS, exception handler
│   │   ├── config.py                      # All env vars, single source of truth
│   │   ├── routers/analytics.py           # 5 analytics endpoints (reads from snapshot)
│   │   ├── services/
│   │   │   ├── auth_client.py             # Login + retry-on-401 helper
│   │   │   ├── data_collector.py          # Paginated fetch → DataFrames
│   │   │   └── analytics_engine.py        # pandas compute functions
│   │   ├── scheduler/refresh_job.py       # APScheduler background refresh
│   │   ├── state/snapshot.py              # SnapshotStore — atomic in-place update
│   │   ├── schemas/error.py               # ErrorResponse matching Java shape
│   │   └── security/jwt_verifier.py       # PyJWT verification + FastAPI dependency
│   ├── INSIGHTS.md                        # Three findings from test data
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
├── ml-service/                             # Semantic search + review quality, Python / FastAPI
│   ├── app/
│   │   ├── main.py                        # FastAPI app, lifespan, CORS, exception handler, scheduler wiring
│   │   ├── config.py                      # All env vars, single source of truth
│   │   ├── routers/
│   │   │   ├── search.py                  # /api/ml/search, /api/ml/prompts/{id}/similar
│   │   │   ├── review_quality.py          # /api/ml/review-quality
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── auth_client.py             # Login + retry-on-401 helper
│   │   │   ├── data_collector.py          # Paginated fetch → plain list[dict]
│   │   │   ├── hf_client.py               # Hugging Face client — cold-start retry, rate-limit handling
│   │   │   ├── search_engine.py           # Cosine similarity + ranking
│   │   │   └── review_quality.py          # Score/sentiment mapping logic
│   │   ├── scheduler/refresh_job.py       # APScheduler incremental refresh (embeddings + sentiment)
│   │   ├── state/
│   │   │   ├── vector_store.py            # In-memory prompt embeddings, thread-safe
│   │   │   └── review_store.py            # In-memory review sentiment results, thread-safe
│   │   ├── schemas/error.py               # ErrorResponse matching Java shape
│   │   └── security/jwt_verifier.py       # JWT verification + FastAPI dependency
│   ├── README.md                          # Setup guide + documented design decisions
│   ├── ML_FINDINGS.md                     # Real search/flagging examples from test data
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
├── prompt-service/                        # Prompt CRUD, auth, attachments, cache
│   ├── src/main/java/com/ats/prompt_service/
│   │   ├── controller/                    # PromptController, AuthenticationController
│   │   ├── service/                       # PromptService (+ impl), CloudinaryService
│   │   ├── security/                      # JwtAuthenticationFilter
│   │   ├── config/                        # SecurityConfig, CORS, Redis cache config
│   │   ├── entity/Prompt.java
│   │   ├── dto/response/                  # PromptResponse, PromptPageResponse
│   │   └── exception/
│   ├── src/main/resources/application.properties
│   └── pom.xml
│
├── prompt-review-service/                 # Reviews, digest, async, pagination
│   ├── src/main/java/com/ats/prompt_review_service/prompt_review/
│   │   ├── controller/ReviewController.java
│   │   ├── service/                       # ReviewService (+ impl), ReviewDigestService, NotificationService
│   │   ├── scheduler/ReviewDigestScheduler.java
│   │   ├── security/                      # JwtAuthenticationFilter
│   │   ├── config/                        # SecurityConfig, CORS, AsyncConfig
│   │   ├── repository/ReviewFileRepository.java
│   │   ├── client/PromptServiceClient.java
│   │   ├── entity/Review.java
│   │   └── dto/response/                  # ReviewPageResponse, ReviewDigestResponse
│   ├── reviews/                           # JSON file storage (auto-created)
│   ├── src/main/resources/application.properties
│   └── pom.xml
│
├── frontend/                              # React + Vite workspace
│   ├── src/App.jsx
│   ├── src/App.css
│   └── .env.example
│
└── README.md
```

---

## Tech Stack

| Technology | Used in | Purpose |
|---|---|---|
| Spring Boot 3.x | Both | Application framework |
| Spring Security + JJWT | Both | JWT issuance/validation |
| Spring Data JPA + SQLite | prompt-service | ORM / embedded database |
| Spring Cache + Redis | prompt-service | Caching the single-prompt lookup |
| Cloudinary Java SDK | prompt-service | Attachment storage |
| Spring Scheduling | prompt-review-service | Recurring digest job |
| Spring Async | prompt-review-service | Background notification on review creation |
| RestTemplate | prompt-review-service | HTTP calls to prompt-service |
| SpringDoc OpenAPI 2.x | Both | Swagger UI |
| React 19 + Vite | frontend | UI |
| FastAPI + uvicorn | analytics-service | Web framework + ASGI server |
| pandas | analytics-service | DataFrame aggregation and analytics computation |
| httpx | analytics-service | Async HTTP client for paginated data collection |
| PyJWT | analytics-service | JWT verification (same shared secret as Java services) |
| APScheduler | analytics-service, ml-service | Background refresh job |
| python-dotenv | analytics-service, ml-service | Environment variable loading |
| FastAPI + uvicorn | ml-service | Web framework + ASGI server |
| httpx | ml-service | Async HTTP client for paginated data collection |
| PyJWT | ml-service | JWT verification (same shared secret as the other three services) |
| huggingface_hub | ml-service | Official SDK for the Hugging Face Inference API — routes to the current `router.huggingface.co` endpoint, exposes cold-start (`InferenceTimeoutError`) and other HTTP failures (`HfHubHTTPError`) as distinct exception types |
| numpy | ml-service | Cosine similarity computation for semantic search ranking |

---

## Known limitations

Worth knowing about going in, rather than discovering during a demo:

- **Single shared login, not per-user accounts.** There is one `AUTH_USERNAME`/`AUTH_PASSWORD` for the whole system — `reviewerName` is a free-text field, not a verified identity. Anyone with a valid token can see and act on all prompts/reviews.
- **`prompt-review-service`'s storage is a flat directory of JSON files**, one per review — `findAll()`/paginated listing reads and sorts the full matching set in memory (no database-level `LIMIT`/`OFFSET`), since there's no query engine underneath. Fine at demo scale; would need a real database or an in-memory index to stay fast at high review volumes.
- **Client-side attachment type-checking is a UX nicety only** — the authoritative check is server-side.
- **No token refresh** — once a JWT expires, the next request returns `401` and the frontend returns to the login screen.
- **`analytics-service` uses the same login account as the human frontend user.** In a real system, a background machine caller would have its own separate credentials with appropriate scope — using the same account collapses audit trails (you can't tell from logs whether a `GET /api/prompts` call came from a human or the analytics refresh job) and makes independent rotation impossible. Flagged deliberately rather than presented as correct design.
- **`analytics-service` has no health check on `prompt-service` or `prompt-review-service`.** Both Java services currently have no working health check endpoint (`/actuator/health` is not available — `spring-boot-starter-actuator` is not in either `pom.xml`, and no custom `/health` route exists). `analytics-service`'s own `GET /health` endpoint is a new pattern introduced in Week 3, not one carried over from the Java services.
- **analytics-service's snapshot can be stale** by up to `ANALYTICS_REFRESH_INTERVAL_SEC` seconds (default 5 minutes). The `lastRefreshedAt` field in `/api/analytics/overview` always shows when the data was last updated so callers can judge freshness themselves.
- **`ml-service` uses the same shared login account as `analytics-service` and the human frontend user.** `prompt-service` currently recognizes exactly one hardcoded account — there is no real per-service credential distinction on the `prompt-service` side. `ml-service`'s `ML_SERVICE_USERNAME`/`PASSWORD` are set to that same shared account, not a genuinely separate one. Same audit-trail and rotation limitations as analytics-service's equivalent note above, flagged deliberately rather than presented as correct design.
- **`ml-service`'s vector store and review-sentiment store are in-memory only** and reset on service restart — the first refresh cycle after any restart re-embeds and re-scores everything from scratch. Similarly, its data can be stale by up to `ML_REFRESH_INTERVAL_SEC` seconds, same tradeoff as analytics-service's snapshot.
- **`ml-service`'s review-sentiment model was substituted** from the originally specified `distilbert-base-uncased-finetuned-sst-2-english`, which is no longer served on Hugging Face's free `hf-inference` provider, to `cardiffnlp/twitter-roberta-base-sentiment-latest`. See the ML API section above and `ml-service/ML_FINDINGS.md` for details.
%%{init: {
  'theme': 'base',
  'themeVariables': {
    'background': '#ffffff',
    'primaryColor': '#fff4ea',
    'primaryTextColor': '#3a2f28',
    'primaryBorderColor': '#e8a26b',
    'secondaryColor': '#eaf4ff',
    'secondaryBorderColor': '#7fb3e0',
    'tertiaryColor': '#fdf6e3',
    'tertiaryBorderColor': '#e0c26b',
    'lineColor': '#8a8378',
    'fontFamily': 'Segoe UI, Helvetica, Arial, sans-serif'
  }
}}%%
flowchart TB
    subgraph Client
        FE["React Frontend<br/>Vite · localhost:5173"]
    end

    subgraph PS["prompt-service · localhost:8000"]
        PSAuth["POST /api/auth/login<br/>(issues JWT)"]
        PSApi["/api/prompts<br/>CRUD + pagination"]
        PSCache["Spring Cache<br/>(Redis)"]
        PSDb[("SQLite<br/>prompt_manager.db")]
    end

    subgraph RS["prompt-review-service · localhost:8001"]
        RSApi["/api/reviews<br/>CRUD + pagination"]
        RSDigest["@Scheduled digest job<br/>GET /api/reviews/digest/latest"]
        RSAsync["@Async notification<br/>notifications.log"]
        RSFiles[("JSON file storage<br/>/reviews/*.json")]
    end

    subgraph AS["analytics-service · localhost:8002"]
        ASApi["/api/analytics/*<br/>5 read-only endpoints"]
        ASScheduler["APScheduler<br/>background refresh"]
        ASSnapshot[("In-memory snapshot<br/>SnapshotStore")]
    end

    Cloudinary[("Cloudinary<br/>attachment storage")]

    FE -- "Bearer JWT on every request" --> PSAuth
    FE -- "Bearer JWT on every request" --> PSApi
    FE -- "Bearer JWT on every request" --> RSApi
    FE -- "Bearer JWT on every request" --> RSDigest
    FE -- "Bearer JWT on every request" --> ASApi

    PSApi --> PSCache --> PSDb
    PSApi -- "upload / delete attachment" --> Cloudinary

    RSApi --> RSFiles
    RSApi -- "GET /api/prompts/{id}<br/>(validates + snapshots, hits cache)" --> PSApi
    RSDigest --> RSFiles
    RSAsync --> RSFiles

    ASScheduler -- "GET /api/prompts (paginated)" --> PSApi
    ASScheduler -- "GET /api/reviews (paginated)" --> RSApi
    ASScheduler --> ASSnapshot
    ASApi --> ASSnapshot
```

All three services are fully independent — no shared database, no shared codebase, communication only over HTTP. `analytics-service` logs in once at startup using its own credentials (same login endpoint as the frontend, same shared JWT secret — see Known Limitations), pages through all prompts and reviews on a schedule, and stores the result in an in-memory snapshot that all five analytics endpoints read from.

| Service | Port | Storage | Stack |
|---|---|---|---|
| `prompt-service` | `8000` | SQLite (`prompt_manager.db`) + Redis cache | Java 21 / Spring Boot 3.1.0 |
| `prompt-review-service` | `8001` | Flat JSON files (`/reviews/`) | Java 17 / Spring Boot 3.3.5 |
| `analytics-service` | `8002` | In-memory snapshot (no database) | Python 3.11+ / FastAPI |
| `frontend` | `5173` (dev) | — (calls all three services directly) | React 19 / Vite |

---

## What's in this system

| Capability | Where | Notes |
|---|---|---|
| **JWT authentication** | Both services | Shared secret, single login account, `Authorization: Bearer <token>` required on everything except `/api/auth/login` and health/docs endpoints |
| **Cloud file attachments** | `prompt-service` | One attachment per prompt via Cloudinary, with content-type allow-listing and upload-size limits |
| **Caching** | `prompt-service` | Redis-backed `@Cacheable`/`@CachePut`/`@CacheEvict` on the single-prompt lookup |
| **Scheduled digest** | `prompt-review-service` | Recurring job computing total reviews, average score, and top-rated prompt |
| **Async notifications** | `prompt-review-service` | Review creation triggers a background notification without blocking the HTTP response |
| **Pagination, sorting, filtering** | Both services | `page`/`size`/`sortBy`/`direction` plus resource-specific filters (`tag`, `promptId`) |
| **CORS** | Both services | Configured to allow the frontend's cross-origin requests, origin(s) driven by an env var |
| **React frontend** | `frontend/` | Login, prompt library with pagination/sort/filter, attachment management, review submission, live digest strip |

---

## Initial Setup Guide

### 1. Prerequisites

- **JDK**: JDK 17 or JDK 21 (`prompt-service` uses JDK 21; `prompt-review-service` uses JDK 17). Ensure `JAVA_HOME` points to the right one when building each service.
- **Node.js 20+** (for the frontend)
- **Maven** (optional — both services bundle the Maven Wrapper, `mvnw`/`mvnw.cmd`)
- **A Cloudinary account** (free tier) — needed for attachment uploads in `prompt-service`
- **A Redis instance** (free tier works, e.g. Upstash/Redis Cloud) — needed for `prompt-service`'s cache
- **HTTP client**: cURL, Postman, or the built-in Swagger UI

### 2. IDE Setup & Lombok Annotation Processing

This repo uses **Lombok**. To avoid IDE errors like "Cannot find symbol builder()":

**IntelliJ IDEA**: Settings → Build, Execution, Deployment → Compiler → Annotation Processors → check **"Enable annotation processing"**.

**VS Code**: install the **Extension Pack for Java** and **Lombok Annotations Support for VS Code**.

### 3. Environment configuration

Neither service commits a real `.env` — copy each `.env.example` and fill in your own values:

```bash
cp prompt-service/.env.example prompt-service/.env
cp prompt-review-service/.env.example prompt-review-service/.env
cp frontend/.env.example frontend/.env
```

#### `prompt-service/.env`

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Shared HS256 signing key — **must match** `prompt-review-service`'s value |
| `JWT_EXPIRATION_MS` | How long an issued token stays valid |
| `AUTH_USERNAME` / `AUTH_PASSWORD` | The single login account's credentials |
| `CLOUDINARY_CLOUD_NAME` / `CLOUDINARY_API_KEY` / `CLOUDINARY_API_SECRET` | Cloudinary account credentials |
| `MAX_ATTACHMENT_FILE_SIZE` / `MAX_ATTACHMENT_REQUEST_SIZE` | Spring's multipart size limits (e.g. `5MB`) |
| `REDIS_HOST` / `REDIS_PORT` (and any auth vars your Redis provider requires) | Cache connection |
| `CORS_ALLOWED_ORIGINS` | Comma-separated list of origins allowed to call this API (e.g. `http://localhost:5173`) |

#### `prompt-review-service/.env`

| Variable | Purpose |
|---|---|
| `JWT_SECRET` | Must be **identical** to `prompt-service`'s value |
| `DIGEST_INTERVAL_MS` | How often the scheduled digest job runs |
| `NOTIFICATION_EXECUTOR_CORE_POOL_SIZE` / `_MAX_POOL_SIZE` / `_QUEUE_CAPACITY` / `_THREAD_NAME_PREFIX` | Dedicated thread pool for async notifications |
| `CORS_ALLOWED_ORIGINS` | Same purpose as above, for this service |

#### `frontend/.env`

| Variable | Purpose |
|---|---|
| `VITE_PROMPT_SERVICE_URL` | Base URL for `prompt-service` (default `http://localhost:8000`) |
| `VITE_REVIEW_SERVICE_URL` | Base URL for `prompt-review-service` (default `http://localhost:8001`) |

> **`JWT_SECRET` must be the exact same value in both backend `.env` files** — this is what lets a token issued by `prompt-service` be trusted by `prompt-review-service` without either one storing a session.

#### `analytics-service/.env`

Copy `analytics-service/.env.example` and fill in your values:

```bash
cp analytics-service/.env.example analytics-service/.env
```

| Variable | Purpose |
|---|---|
| `ANALYTICS_SERVICE_PORT` | Port analytics-service runs on (default `8002`) |
| `JWT_SECRET` | **Must be identical** to `prompt-service` and `prompt-review-service` — analytics-service verifies incoming tokens with the same key |
| `PROMPT_SERVICE_URL` | Base URL for prompt-service (default `http://localhost:8000`) |
| `REVIEW_SERVICE_URL` | Base URL for prompt-review-service (default `http://localhost:8001`) |
| `ANALYTICS_SERVICE_USERNAME` / `ANALYTICS_SERVICE_PASSWORD` | Credentials analytics-service uses to log in and call the other two services — see Known Limitations |
| `ANALYTICS_REFRESH_INTERVAL_SEC` | How often the background refresh recomputes the snapshot (default `300`) |
| `CORS_ALLOWED_ORIGINS` | Comma-separated origins allowed to call analytics-service (e.g. `http://localhost:5173`) |

> **`JWT_SECRET` must be the exact same value across all three backend `.env` files.** analytics-service verifies tokens using PyJWT with the same base64-decoded key that the Java services use via JJWT's `Decoders.BASE64.decode()` — confirmed and matched during implementation.

### 4. Build

```bash
cd prompt-service && ./mvnw clean install -DskipTests && cd ..
cd prompt-review-service && ./mvnw clean install -DskipTests && cd ..
cd frontend && npm install && cd ..
```
(On Windows, use `mvnw.cmd` instead of `./mvnw`.)

```bash
cd analytics-service && python -m venv venv
```
```powershell
# Windows PowerShell
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
```bash
# macOS / Linux
source venv/bin/activate
pip install -r requirements.txt
```

### 5. Run — start in this order

`analytics-service` logs in to `prompt-service` at startup — so `prompt-service` must be up first. `review-service` must also be up before `analytics-service`'s first scheduled refresh runs, or the refresh will partially fail (prompt data will load, review data won't).

```bash
cd prompt-service && ./mvnw spring-boot:run        # http://localhost:8000
```
```bash
cd prompt-review-service && ./mvnw spring-boot:run # http://localhost:8001
```
```bash
cd analytics-service
# activate venv first (see Build above), then:
uvicorn app.main:app --port 8002                   # http://localhost:8002
```
```bash
cd frontend && npm run dev                          # http://localhost:5173
```

Open the frontend, log in, and use the **Analytics** tab to view the dashboard. Analytics data refreshes on the interval set by `ANALYTICS_REFRESH_INTERVAL_SEC` — the first refresh runs immediately at startup so data is available from the moment the service starts.

---

## Swagger UI

| Service | Swagger UI | OpenAPI JSON |
|---|---|---|
| prompt-service | http://localhost:8000/swagger-ui.html | http://localhost:8000/v3/api-docs |
| prompt-review-service | http://localhost:8001/swagger-ui.html | http://localhost:8001/api-docs |

---

## API Reference

All endpoints below (except login and health checks) require `Authorization: Bearer <token>`, obtained from `POST /api/auth/login`.

## Analytics API — `analytics-service` — `/api/analytics`

All endpoints require `Authorization: Bearer <token>` (same token issued by `prompt-service`'s `/api/auth/login`). The health check at `GET /health` is unauthenticated.

| Endpoint | Returns |
|---|---|
| `GET /api/analytics/overview` | Total prompts, total reviews, overall average score, prompts with attachment, most used tag, last refresh timestamp |
| `GET /api/analytics/trends?interval=day\|week&days=30` | Prompts created and reviews submitted bucketed by day or week over the requested window, zero-filled |
| `GET /api/analytics/tags` | Per tag: prompt count and average review score, sorted by score descending. Tags with no reviews show `null` score |
| `GET /api/analytics/leaderboard` | Top 5 reviewers by review count; top and bottom 5 prompts by average score (≥2 reviews required — threshold stated in response) |
| `GET /api/analytics/correlation` | Pearson correlation between prompt content length and average score, with sample size and plain-language caveat. Returns `null` if sample size < 3 |
| `GET /health` | `{"status": "UP"}` — unauthenticated |

**Notes on trends endpoint:**
- `interval=week` buckets use Sunday as the week-ending day (pandas `W-SUN` convention).
- A small `days` value with `interval=week` may return zero or few buckets if no Sunday falls in the window — documented behavior, not a bug.
- All endpoints read from an in-memory snapshot refreshed on a schedule, not live from the other services on every request.

### Authentication — `prompt-service`

```
POST /api/auth/login
```
```json
{ "username": "admin", "password": "yourpassword" }
```
**Response:** `200 OK` → `{ "token": "<jwt>" }`. **401** on bad credentials.

### Prompts — `prompt-service` — `/api/prompts`

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/prompts` | Create a prompt |
| `GET` | `/api/prompts/{id}` | Get one prompt — **cached** |
| `GET` | `/api/prompts` | Paginated list — see below |
| `PUT` | `/api/prompts/{id}` | Full update |
| `PATCH` | `/api/prompts/{id}` | Partial update |
| `DELETE` | `/api/prompts/{id}` | Delete |
| `GET` | `/api/prompts/{id}/exists` | `{ "exists": true }` |
| `POST` | `/api/prompts/{id}/attachment` | Multipart file upload → Cloudinary |
| `DELETE` | `/api/prompts/{id}/attachment` | Remove the attachment |

**Pagination / sorting / filtering:**
```
GET /api/prompts?page=0&size=10&sortBy=name&direction=desc&tag=writing
```
- Defaults: `page=0`, `size=10` — applied automatically if omitted.
- `sortBy` accepts any real `Prompt` field (e.g. `name`, `createdAt`, `modelTarget`).
- `tag` filters by tag, same as Week 1.
- **Response shape:**
```json
{
  "content": [ /* prompts for this page */ ],
  "totalElements": 42,
  "totalPages": 5,
  "currentPage": 0,
  "pageSize": 10
}
```

**Attachment upload:** accepts images (`jpeg/png/gif/webp`) and common docs (`pdf/txt/doc/docx`). Returns `400` for missing/unsupported files, `404` if the prompt doesn't exist, and `502`/`503` if Cloudinary itself is unreachable.

### Reviews — `prompt-review-service` — `/api/reviews`

| Method | Path | Notes |
|---|---|---|
| `POST` | `/api/reviews` | Create a review — triggers an async notification |
| `GET` | `/api/reviews` | Paginated list — see below |
| `GET` | `/api/reviews/{id}` | Get one review |
| `GET` | `/api/reviews/{promptId}/summary` | Total/average/feedback for one prompt |
| `GET` | `/api/reviews/digest/latest` | Latest computed digest (`204` if the job hasn't run yet) |

```
GET /api/reviews?page=0&size=10&sortBy=score&direction=desc&promptId=<uuid>
```
Same response shape as the prompts endpoint (`content`/`totalElements`/`totalPages`/`currentPage`/`pageSize`). `promptId` filters to one prompt's reviews, same as Week 1.

**Digest response:**
```json
{
  "totalReviews": 12,
  "averageScore": 4.3,
  "highestScoringPromptId": "030bd797-...",
  "generatedAt": "2026-07-29T10:00:00"
}
```

---

## Data Models

### Prompt (`prompt-service`)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Auto-generated |
| `name` | String | Required |
| `description` | String | Optional |
| `content` | String | Required |
| `tags` | String | Comma-separated |
| `modelTarget` | String | e.g. `gpt-4o-mini` |
| `attachmentUrl` | String | Nullable — Cloudinary secure URL |
| `attachmentPublicId` | String | Nullable — Cloudinary's internal id, needed to delete the file |
| `createdAt` / `updatedAt` | ISO-8601 datetime | Auto-set |

### Review (`prompt-review-service`)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID | Auto-generated |
| `promptId` | UUID | Must exist in `prompt-service` |
| `promptSnapshot` | String | Copy of the prompt's content at review time |
| `reviewerName` | String | |
| `score` | Integer | 1–5 |
| `feedback` | String | |
| `reviewedAt` | ISO-8601 datetime | Auto-set |

---

## Error Responses

```json
{
  "timestamp": "2026-07-15T09:43:25.387",
  "status": 404,
  "error": "Not Found",
  "message": "Prompt not found with id: ...",
  "path": "/api/prompts/...",
  "validationErrors": null
}
```

| Status | Cause |
|---|---|
| `400` | Validation failed, unsupported attachment type, or malformed request |
| `401` | Missing, invalid, or expired JWT |
| `404` | Prompt or review not found |
| `502` / `503` | Cloudinary (or, for review-service, prompt-service) unreachable |
| `500` | Unhandled server error |

---
## Insights

See `analytics-service/INSIGHTS.md` for three findings from the system's own test data, including an honest assessment of what the data is too thin to conclude. The short version: with 11 prompts and 7 reviews, no statistically meaningful findings are possible — the write-up says so explicitly rather than dressing up a small sample as a trend.

## Project Structure

```
prompt-service-p2/
├── analytics-service/                     # Analytics, Python / FastAPI
│   ├── app/
│   │   ├── main.py                        # FastAPI app, lifespan, CORS, exception handler
│   │   ├── config.py                      # All env vars, single source of truth
│   │   ├── routers/analytics.py           # 5 analytics endpoints (reads from snapshot)
│   │   ├── services/
│   │   │   ├── auth_client.py             # Login + retry-on-401 helper
│   │   │   ├── data_collector.py          # Paginated fetch → DataFrames
│   │   │   └── analytics_engine.py        # pandas compute functions
│   │   ├── scheduler/refresh_job.py       # APScheduler background refresh
│   │   ├── state/snapshot.py              # SnapshotStore — atomic in-place update
│   │   ├── schemas/error.py               # ErrorResponse matching Java shape
│   │   └── security/jwt_verifier.py       # PyJWT verification + FastAPI dependency
│   ├── INSIGHTS.md                        # Three findings from test data
│   ├── requirements.txt
│   ├── .env.example
│   └── .gitignore
├── prompt-service/                        # Prompt CRUD, auth, attachments, cache
│   ├── src/main/java/com/ats/prompt_service/
│   │   ├── controller/                    # PromptController, AuthenticationController
│   │   ├── service/                       # PromptService (+ impl), CloudinaryService
│   │   ├── security/                      # JwtAuthenticationFilter
│   │   ├── config/                        # SecurityConfig, CORS, Redis cache config
│   │   ├── entity/Prompt.java
│   │   ├── dto/response/                  # PromptResponse, PromptPageResponse
│   │   └── exception/
│   ├── src/main/resources/application.properties
│   └── pom.xml
│
├── prompt-review-service/                 # Reviews, digest, async, pagination
│   ├── src/main/java/com/ats/prompt_review_service/prompt_review/
│   │   ├── controller/ReviewController.java
│   │   ├── service/                       # ReviewService (+ impl), ReviewDigestService, NotificationService
│   │   ├── scheduler/ReviewDigestScheduler.java
│   │   ├── security/                      # JwtAuthenticationFilter
│   │   ├── config/                        # SecurityConfig, CORS, AsyncConfig
│   │   ├── repository/ReviewFileRepository.java
│   │   ├── client/PromptServiceClient.java
│   │   ├── entity/Review.java
│   │   └── dto/response/                  # ReviewPageResponse, ReviewDigestResponse
│   ├── reviews/                           # JSON file storage (auto-created)
│   ├── src/main/resources/application.properties
│   └── pom.xml
│
├── frontend/                              # React + Vite workspace
│   ├── src/App.jsx
│   ├── src/App.css
│   └── .env.example
│
└── README.md
```

---

## Tech Stack

| Technology | Used in | Purpose |
|---|---|---|
| Spring Boot 3.x | Both | Application framework |
| Spring Security + JJWT | Both | JWT issuance/validation |
| Spring Data JPA + SQLite | prompt-service | ORM / embedded database |
| Spring Cache + Redis | prompt-service | Caching the single-prompt lookup |
| Cloudinary Java SDK | prompt-service | Attachment storage |
| Spring Scheduling | prompt-review-service | Recurring digest job |
| Spring Async | prompt-review-service | Background notification on review creation |
| RestTemplate | prompt-review-service | HTTP calls to prompt-service |
| SpringDoc OpenAPI 2.x | Both | Swagger UI |
| React 19 + Vite | frontend | UI |
| FastAPI + uvicorn | analytics-service | Web framework + ASGI server |
| pandas | analytics-service | DataFrame aggregation and analytics computation |
| httpx | analytics-service | Async HTTP client for paginated data collection |
| PyJWT | analytics-service | JWT verification (same shared secret as Java services) |
| APScheduler | analytics-service | Background refresh job |
| python-dotenv | analytics-service | Environment variable loading |

---

## Known limitations

Worth knowing about going in, rather than discovering during a demo:

- **Single shared login, not per-user accounts.** There is one `AUTH_USERNAME`/`AUTH_PASSWORD` for the whole system — `reviewerName` is a free-text field, not a verified identity. Anyone with a valid token can see and act on all prompts/reviews.
- **`prompt-review-service`'s storage is a flat directory of JSON files**, one per review — `findAll()`/paginated listing reads and sorts the full matching set in memory (no database-level `LIMIT`/`OFFSET`), since there's no query engine underneath. Fine at demo scale; would need a real database or an in-memory index to stay fast at high review volumes.
- **Client-side attachment type-checking is a UX nicety only** — the authoritative check is server-side.
- **No token refresh** — once a JWT expires, the next request returns `401` and the frontend returns to the login screen.
- **`analytics-service` uses the same login account as the human frontend user.** In a real system, a background machine caller would have its own separate credentials with appropriate scope — using the same account collapses audit trails (you can't tell from logs whether a `GET /api/prompts` call came from a human or the analytics refresh job) and makes independent rotation impossible. Flagged deliberately rather than presented as correct design.
- **`analytics-service` has no health check on `prompt-service` or `prompt-review-service`.** Both Java services currently have no working health check endpoint (`/actuator/health` is not available — `spring-boot-starter-actuator` is not in either `pom.xml`, and no custom `/health` route exists). `analytics-service`'s own `GET /health` endpoint is a new pattern introduced in Week 3, not one carried over from the Java services.
- **analytics-service's snapshot can be stale** by up to `ANALYTICS_REFRESH_INTERVAL_SEC` seconds (default 5 minutes). The `lastRefreshedAt` field in `/api/analytics/overview` always shows when the data was last updated so callers can judge freshness themselves.
