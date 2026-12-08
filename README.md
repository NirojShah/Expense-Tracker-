# Expense Tracker API

A minimal FastAPI and PostgreSQL foundation. Expense operations, business rules,
and agent integrations are intentionally not included yet.

## Setup

1. Create a PostgreSQL database named `expense_tracker`.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `DATABASE_URL` to your PostgreSQL
   connection string.
4. Start the API with `uvicorn app.main:app --reload`.

The health endpoint is available at `/health`. The expense table model and
database session dependency are ready for future API and business logic. Schema
migrations are not configured in this initial foundation.
