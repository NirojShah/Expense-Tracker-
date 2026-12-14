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

    def connect(self) -> imaplib.IMAP4_SSL:
        connection = imaplib.IMAP4_SSL(self._imap_host)
        login_status, _ = connection.login(
            self._email_address,
            self._app_password,
        )
        if login_status != "OK":
            connection.shutdown()
            raise RuntimeError("Gmail login failed.")

        select_status, _ = connection.select("INBOX")
        if select_status != "OK":
            connection.shutdown()
            raise RuntimeError("Gmail inbox selection failed.")

        self._connection = connection
        return connection

    def fetch_message_ids(self, bank_addresses: Iterable[str]) -> list[bytes]:
        connection = self._connection or self.connect()
        query = build_imap_sender_query(bank_addresses)
        status, data = connection.search(None, query)
        if status != "OK":
            raise RuntimeError("Gmail message search failed.")

        return data[0].split()

    def read_bank_emails(
        self,
        bank_addresses: Iterable[str],
    ) -> list[dict[str, str]]:
        emails: list[dict[str, str]] = []

        try:
            connection = self._connection or self.connect()
            message_ids = self.fetch_message_ids(bank_addresses)

            for message_id in message_ids:
                status, data = connection.fetch(message_id, "(RFC822)")
                if status != "OK":
                    raise RuntimeError("Gmail message fetch failed.")

                response = data[0]
                if not isinstance(response, tuple) or not isinstance(
                    response[1],
                    bytes,
                ):
                    raise RuntimeError("Gmail returned an invalid message.")

                emails.append(parse_email_message(response[1]))
        finally:
            if self._connection is not None:
                self._connection.logout()
                self._connection = None

        return emails
