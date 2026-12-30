# Qredi Backend

REST API for **Qredi**, an alternative credit scoring platform for Indonesian small businesses (UMKM) that lack formal credit history. It handles accounts, business profiles, QRIS transactions, credit scores, loans and lender matching, and calls a separate machine learning service to produce each score.

Built for the 2026 Bank Indonesia x OJK hackathon, where Qredi placed in the **Top 40 of the student category**.

**Stack:** FastAPI, PostgreSQL, SQLAlchemy 2, Alembic, Pydantic 2, JWT + Argon2, uv, Docker, GitHub Actions

## How it works

```mermaid
flowchart LR
    U[UMKM / Lender / Admin] -->|JWT| B[Qredi Backend<br/>FastAPI]
    B --> D[(PostgreSQL)]
    B -->|internal token| X[Scoring service<br/>XGBoost + SHAP]
    X -->|reads transactions and loans,<br/>writes scores| D
```

1. A lender or admin calls `POST /api/v1/acs-scores/{user_id}/score`.
2. The backend checks their role, then calls the scoring service with an internal token.
3. The scoring service reads that business's QRIS and loan history, scores it, and saves the result.
4. The backend returns the score, the risk level and the reasons behind it.

Example response (seeded data, shortened):

```json
{
  "acs_score": 34.3,
  "risk_level": "high",
  "is_cold_start": false,
  "transaction_count": 2025,
  "business_explanation": [
    {
      "category": "Cash flow consistency",
      "impact": "positive",
      "summary": "Revenue is steady month to month"
    }
  ]
}
```

## Project structure

Each feature follows the same path: **router → service → repository → model**.

```
app/
├── api/v1/         HTTP routes, role checks, request and response types
├── services/       business logic, plus the scoring service client
├── repositories/   database queries
├── models/         SQLAlchemy tables
├── schemas/        Pydantic schemas
└── core/           settings, password hashing, JWT, role guard
migration/          Alembic migrations
seeder/             demo data generator
tests/              end-to-end API tests
```

## Roles

| Role | Main abilities |
|---|---|
| `umkm` | Manage their business profile; see their own transactions, scores, loans and matches |
| `lender` | Request scores, view a business's transactions and scores, record loans, respond to matches |
| `admin` | Manage users and organizations, import transactions, view flagged transactions and audit logs |

Routes are guarded with a reusable dependency:

```python
@router.get("/overdue", dependencies=[Depends(require_roles(UserRole.ADMIN))])
```

To add a role, add it to `UserRole` in `app/models/enums.py`, create a migration for the Postgres enum, then use it in `require_roles(...)`.

## API overview

All routes start with `/api/v1`. Full interactive docs are at `/docs` when the server is running.

| Route | Purpose |
|---|---|
| `/auth` | Register and log in |
| `/users` | Current user and user management |
| `/organizations` | Banks, fintechs, cooperatives and multifinance companies |
| `/umkm-profiles`, `/lender-profiles` | Business and lender profiles |
| `/qris-transactions` | Import and view QRIS transactions |
| `/acs-scores` | Run a new credit score |
| `/scores` | Latest score, history and filtering by risk level |
| `/loans` | Loan records, repayments and defaults |
| `/matches` | Matching between businesses and lenders |
| `/audit-logs` | Activity logs |

## Run it locally

You need [uv](https://docs.astral.sh/uv/) and PostgreSQL. The project uses Python 3.14, which uv can install for you.

**1. Install**

```bash
git clone https://github.com/Qredi/Qredi_Backend.git
cd Qredi_Backend
uv sync
```

**2. Create a `.env` file**

```env
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/qredi
JWT_SECRET=<a long random string>
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60
INTERNAL_SERVICE_TOKEN=<another long random string>
XGBOOST_SERVICE_URL=http://localhost:8002
```

You can generate each secret with `openssl rand -hex 32`.

**3. Create the tables, then start the server**

```bash
uv run alembic upgrade head
uv run uvicorn main:app --reload
```

The API runs at `http://localhost:8000`.

**4. Add demo data (optional)**

```bash
uv run python -m seeder.seeder
```

This creates 14 demo users, about 21,000 QRIS transactions and 11 loans, and saves the demo logins to `generated_credentials.json`. Use it on a local database only.

**5. Enable scoring (optional)**

Run the `xgboost_service` from [AI-Integration](https://github.com/Qredi/AI-Integration) on port 8002, with the same `DATABASE_URL` and `INTERNAL_SERVICE_TOKEN`. Without it, everything works except `/acs-scores`, which returns a 502 error.

## Tests

```bash
export DATABASE_URL=sqlite:///:memory: INTERNAL_SERVICE_TOKEN=test JWT_SECRET=test-secret JWT_ALGORITHM=HS256
uv run pytest
uv run ruff check .
```

The tests cover login, role permissions and every main feature. Each one gets its own in-memory database.

## CI/CD

GitHub Actions runs linting, tests and a migration check against PostgreSQL 16 on every pull request to `main`. Pushing to `main` also builds a Docker image, publishes it to GitHub Container Registry and deploys it over SSH.

## Project status

This is a hackathon prototype, not a production lending system. The demo data is synthetic, and the scoring model was trained on a public dataset rather than real QRIS data.

## Related repository

- [AI-Integration](https://github.com/Qredi/AI-Integration): the scoring model and the assistant that explains scores
