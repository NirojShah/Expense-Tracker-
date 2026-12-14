from collections.abc import Iterable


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


def build_imap_sender_query(addresses: Iterable[str]) -> str:
    normalized_addresses = normalize_email_addresses(addresses)
    query = f'FROM "{normalized_addresses[-1]}"'

    for address in reversed(normalized_addresses[:-1]):
        query = f'(OR FROM "{address}" {query})'

    return query
