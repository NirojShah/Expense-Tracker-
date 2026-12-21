# Expense Tracker API

A minimal FastAPI and PostgreSQL foundation. Expense operations, business rules,
and agent integrations are intentionally not included yet.

## Setup

1. Create a PostgreSQL database named `expense_tracker`.
2. Install dependencies with `pip install -r requirements.txt`.
3. Copy `.env.example` to `.env` and set `DATABASE_URL` to your PostgreSQL
   connection string, `GMAIL_EMAIL` and `GMAIL_APP_PASSWORD` to a Gmail account
   with an app password, and `BANKS` to a comma-separated list of bank aliases
   or sender domains. The aliases `hdfc`, `idfc`, and `axis` resolve to their
   common sender domains; full sender domains can be used for other banks.
4. Start the API with `uvicorn app.main:app --reload`.

The health endpoint is available at `/health`. The expense table model and
database session dependency are ready for future API and business logic. Schema
migrations are not configured in this initial foundation.

`POST /auth/signup` creates a user and returns a bearer access token.
`POST /auth/login` verifies the email and password and returns a bearer access
token. Set `AUTH_SECRET_KEY` to a long random value to sign these tokens.

`GET /mail/daily-summary` searches for messages from the configured bank sender
domains on the first successful request of each date. It stores that date's
debit and credit totals in `daily_bank_summaries`; later requests on that date
return the saved totals without fetching or recalculating the emails. The
summary table is created automatically when the endpoint is first called.
Transaction extraction uses generic currency-amount and debit/credit keywords,
so bank-specific email formats may need adjustments.

`POST`, `GET`, `PUT`, and `DELETE /users/{user_id}/gmail-api-key` manage a
Gmail API key for one user. The API key is accepted by create and update
requests, but it is not included in responses.
