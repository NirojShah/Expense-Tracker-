import os

from dotenv import load_dotenv

load_dotenv()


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
