import re
from collections.abc import Iterable
from email.header import decode_header, make_header
from email import policy
from email.parser import BytesParser


def normalize_email_addresses(addresses: Iterable[str]) -> tuple[str, ...]:
    normalized_addresses: list[str] = []

    for address in addresses:
        normalized = address.strip().lower()
        if not normalized or normalized.count("@") != 1:
            raise ValueError(f"Invalid email address: {address!r}")
        if normalized not in normalized_addresses:
            normalized_addresses.append(normalized)

    if not normalized_addresses:
        raise ValueError("At least one email address is required.")

    return tuple(normalized_addresses)


def normalize_email_domains(domains: Iterable[str]) -> tuple[str, ...]:
    normalized_domains: list[str] = []

    for domain in domains:
        normalized = domain.strip().lower().lstrip("@")
        labels = normalized.split(".")
        if (
            not normalized
            or len(labels) < 2
            or not all(
                re.fullmatch(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?", label)
                for label in labels
            )
        ):
            raise ValueError(f"Invalid email domain: {domain!r}")
        if normalized not in normalized_domains:
            normalized_domains.append(normalized)

    if not normalized_domains:
        raise ValueError("At least one email domain is required.")

    return tuple(normalized_domains)


def build_imap_sender_query(domains: Iterable[str]) -> str:
    normalized_domains = normalize_email_domains(domains)
    query = f'FROM "@{normalized_domains[-1]}"'

    for domain in reversed(normalized_domains[:-1]):
        query = f'(OR FROM "@{domain}" {query})'

    return query


def decode_mime_header(value: str | None) -> str:
    if not value:
        return ""

    return str(make_header(decode_header(value)))


def parse_email_message(raw_message: bytes) -> dict[str, str]:
    message = BytesParser(policy=policy.default).parsebytes(raw_message)
    body_part = message.get_body(preferencelist=("plain", "html"))
    body = body_part.get_content() if body_part is not None else ""

    return {
        "sender": decode_mime_header(message.get("From")),
        "subject": decode_mime_header(message.get("Subject")),
        "date": decode_mime_header(message.get("Date")),
        "body": body,
    }
