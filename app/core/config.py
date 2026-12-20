import os
import re

from dotenv import load_dotenv

load_dotenv()

_BANK_DOMAINS = {
    "hdfc": "hdfcbank.com",
    "idfc": "idfcfirstbank.com",
    "axis": "axisbank.com",
}


def get_ai_provider_name() -> str:
    provider_name = os.getenv("AI_PROVIDER")
    if not provider_name:
        raise RuntimeError("AI_PROVIDER must be set before using an AI provider.")

    return provider_name.strip().lower()


def get_database_url() -> str:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL must be set before using the database.")

    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql+psycopg://"):
        return database_url

    raise ValueError("DATABASE_URL must use PostgreSQL with the psycopg driver.")


def get_auth_secret() -> str:
    secret = os.getenv("AUTH_SECRET_KEY")
    if not secret:
        raise RuntimeError("AUTH_SECRET_KEY must be set before using authentication.")

    return secret


def get_gmail_credentials() -> tuple[str, str]:
    email_address = os.getenv("GMAIL_EMAIL")
    app_password = os.getenv("GMAIL_APP_PASSWORD")
    if not email_address or not app_password:
        raise RuntimeError(
            "GMAIL_EMAIL and GMAIL_APP_PASSWORD must be set before reading Gmail."
        )

    return email_address, app_password


def get_bank_domains() -> tuple[str, ...]:
    configured_banks = os.getenv("BANKS")
    if not configured_banks:
        raise RuntimeError("BANKS must contain at least one bank or sender domain.")

    domains: list[str] = []
    for bank in configured_banks.split(","):
        normalized = bank.strip().lower().lstrip("@")
        if not normalized:
            continue

        domain = _BANK_DOMAINS.get(normalized, normalized)
        if not all(
            re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
            for label in domain.split(".")
        ):
            raise ValueError(f"Invalid bank sender domain: {bank!r}")
        if normalized not in _BANK_DOMAINS and "." not in domain:
            raise ValueError(f"Unknown bank alias: {bank!r}")
        if domain not in domains:
            domains.append(domain)

    if not domains:
        raise RuntimeError("BANKS must contain at least one bank or sender domain.")

    return tuple(domains)
