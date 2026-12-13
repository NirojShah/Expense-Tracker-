# Expense Tracker API

A minimal FastAPI and PostgreSQL foundation. Expense operations, business rules,
and agent integrations are intentionally not included yet.

## Setup

1. Create a PostgreSQL database named `expense_tracker`.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`, set `DATABASE_URL` to your PostgreSQL
   connection string, set `AUTH_SECRET_KEY` to a long random secret, and set
   `AI_PROVIDER` to `gemini`, `openai`, or `anthropic`.
4. Start the API with `uvicorn app.main:app --reload`.

The health endpoint is available at `/health`.

## Authentication

Use `POST /auth/signup` with `name`, `email`, and an 8-128 character `password`
to create a user and receive a bearer access token. Use `POST /auth/login` with
`email` and `password` to authenticate an existing user.

Send the returned access token as `Authorization: Bearer <token>` to
`GET /auth/me` to retrieve the authenticated user.

The expense table model and database session dependency are ready for future
API and business logic. Schema migrations are not configured in this initial
foundation.
