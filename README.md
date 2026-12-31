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

## Android bank SMS processing

The Android companion app is in `android/`. Configure `SMS_BANK_SENDERS` in
`.env` as a comma-separated list of exact sender IDs as they appear in the SMS
inbox, for example `VM-HDFCBK-S,AXISBK`. These values are returned only to an
authenticated user by `GET /sms/bank-senders`.

Open `android/` in Android Studio with JDK 17 and Android SDK 35 installed,
build and install the app on an Android device, and enter the API's HTTPS base
URL and an existing account's email and password. Sign-in uses `POST /auth/login`;
the access token stays in app memory and is not saved. Sync is
manual. The first sync explains the SMS access and requests Android's
`READ_SMS` permission. If granted, the app queries at most the 500 newest
inbox messages from configured sender IDs, then sends matching messages to
`POST /sms/process` using the bearer token. No SMS is read or sent before the
user grants permission and taps the sync button.

The API processes the batch in memory and returns parsed debit/credit totals
and timestamps. It does not store raw SMS text. The configured sender list is
checked again by the API, message text is omitted from the response, and
messages with ambiguous transaction direction are rejected. Keep production
API access behind HTTPS and ensure proxies or observability services do not
log request bodies. Plain HTTP is permitted by the companion only for the
Android emulator host `10.0.2.2`.

`READ_SMS` is a restricted Android permission and distribution through Google
Play is subject to Google's SMS permission policies. The project is intended
for development/internal installation until distribution eligibility and the
privacy disclosures are reviewed.
