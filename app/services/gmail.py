import imaplib
from collections.abc import Iterable

from app.utils.gmail import (
    build_imap_sender_query,
    normalize_email_addresses,
    parse_email_message,
)


class GmailReaderService:
    def __init__(
        self,
        email_address: str,
        app_password: str,
        imap_host: str = "imap.gmail.com",
    ) -> None:
        self._email_address = normalize_email_addresses((email_address,))[0]
        if not app_password:
            raise ValueError("An app password is required.")

        self._app_password = app_password
        self._imap_host = imap_host
        self._connection: imaplib.IMAP4_SSL | None = None
