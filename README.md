# Prompt Management System

A two-service Spring Boot microservice system for creating, managing, and reviewing AI prompts — secured with JWT, backed by cloud file storage and caching, with scheduled/async background work, paginated APIs, and a React frontend.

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

    Cloudinary[("Cloudinary<br/>attachment storage")]

    FE -- "Bearer JWT on every request" --> PSAuth
    FE -- "Bearer JWT on every request" --> PSApi
    FE -- "Bearer JWT on every request" --> RSApi
    FE -- "Bearer JWT on every request" --> RSDigest

    PSApi --> PSCache --> PSDb
    PSApi -- "upload / delete attachment" --> Cloudinary

    RSApi --> RSFiles
    RSApi -- "GET /api/prompts/{id}<br/>(validates + snapshots, hits cache)" --> PSApi
    RSDigest --> RSFiles
    RSAsync --> RSFiles
```

Both services remain fully independent — no shared database, no shared codebase, communication only over HTTP (same as Week 1). The frontend talks to both services directly; `prompt-review-service` also talks to `prompt-service` internally to validate a `promptId` and snapshot the prompt content whenever a review is created — this is the call that benefits from `prompt-service`'s caching layer, since it fires on every single review.

| Service | Port | Storage | Java / Spring Boot |
|---|---|---|---|
| `prompt-service` | `8000` | SQLite (`prompt_manager.db`) + Redis cache | 21 / 3.1.0 |
| `prompt-review-service` | `8001` | Flat JSON files (`/reviews/`) | 17 / 3.3.5 |
| `frontend` | `5173` (dev) | — (calls both services directly) | React 19 / Vite |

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

### 4. Build

```bash
cd prompt-service && ./mvnw clean install -DskipTests && cd ..
cd prompt-review-service && ./mvnw clean install -DskipTests && cd ..
cd frontend && npm install && cd ..
```
(On Windows, use `mvnw.cmd` instead of `./mvnw`.)

### 5. Run — start in this order

```bash
cd prompt-service && ./mvnw spring-boot:run        # http://localhost:8000
```
```bash
cd prompt-review-service && ./mvnw spring-boot:run # http://localhost:8001
```
```bash
cd frontend && npm run dev                          # http://localhost:5173
```

Open the frontend and log in with the `AUTH_USERNAME`/`AUTH_PASSWORD` you set in `prompt-service/.env`.

---

## Swagger UI

| Service | Swagger UI | OpenAPI JSON |
|---|---|---|
| prompt-service | http://localhost:8000/swagger-ui.html | http://localhost:8000/v3/api-docs |
| prompt-review-service | http://localhost:8001/swagger-ui.html | http://localhost:8001/api-docs |

---

## API Reference

All endpoints below (except login and health checks) require `Authorization: Bearer <token>`, obtained from `POST /api/auth/login`.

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

## Project Structure

```
prompt-service-p2/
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

---

## Known limitations

Worth knowing about going in, rather than discovering during a demo:

- **Single shared login, not per-user accounts.** There is one `AUTH_USERNAME`/`AUTH_PASSWORD` for the whole system — `reviewerName` is a free-text field, not a verified identity. Anyone with a valid token can see and act on all prompts/reviews.
- **`prompt-review-service`'s storage is a flat directory of JSON files**, one per review — `findAll()`/paginated listing reads and sorts the full matching set in memory (no database-level `LIMIT`/`OFFSET`), since there's no query engine underneath. Fine at demo scale; would need a real database or an in-memory index to stay fast at high review volumes.
- **Client-side attachment type-checking is a UX nicety only** — the authoritative check is server-side.
- **No token refresh** — once a JWT expires, the next request returns `401` and the frontend returns to the login screen.
