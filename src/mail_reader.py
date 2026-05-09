from __future__ import annotations

import imaplib as _imaplib
from email import message_from_bytes as _message_from_bytes
from email.header import decode_header as _decode_header
from email.header import make_header as _make_header
from email.message import Message as _Message
from email.policy import default as _default
from typing import Iterable as _Iterable

from .models import AppConfig as _AppConfig
from .models import RawEmail as _RawEmail


__all__ = ["fetch_unread_emails"]


def fetch_unread_emails(config: _AppConfig) -> list[_RawEmail]:
    connection = _imaplib.IMAP4_SSL(config.email.imap_host, config.email.imap_port, timeout=30)
    try:
        connection.login(config.email.username, config.email.password)
        status, data = connection.select(config.email.mailbox, readonly=True)
        if status != "OK":
            detail = _format_server_response(data)
            raise RuntimeError(f"Could not open mailbox in read-only mode: {detail}")
        status, data = connection.search(None, "UNSEEN")
        if status != "OK" or not data or not data[0]:
            return []

        ids = data[0].split()[: config.email.max_unread]
        emails: list[_RawEmail] = []
        for message_id in ids:
            status, fetched = connection.fetch(message_id, "(BODY.PEEK[])")
            if status != "OK":
                continue
            raw_bytes = _first_message_bytes(fetched)
            if raw_bytes is None:
                continue
            parsed = _message_from_bytes(raw_bytes, policy=_default)
            emails = emails + [_to_raw_email(message_id.decode("ascii", errors="replace"), parsed)]
        return emails
    finally:
        try:
            connection.logout()
        except _imaplib.IMAP4.error:
            pass


def _first_message_bytes(items: _Iterable[object]) -> bytes | None:
    for item in items:
        if isinstance(item, tuple) and len(item) >= 2 and isinstance(item[1], bytes):
            return item[1]
    return None


def _format_server_response(data: object) -> str:
    if isinstance(data, (list, tuple)):
        return "; ".join(_decode_response_item(item) for item in data)
    return _decode_response_item(data)


def _decode_response_item(item: object) -> str:
    if isinstance(item, bytes):
        return item.decode("utf-8", errors="replace")
    return str(item)


def _to_raw_email(uid: str, message: _Message) -> _RawEmail:
    plain_parts: list[str] = []
    html_parts: list[str] = []
    names: list[str] = []

    if message.is_multipart():
        for part in message.walk():
            if part.is_multipart():
                continue
            filename = part.get_filename()
            if filename:
                names = names + [_decode_mime_text(filename)]
                continue
            content_type = part.get_content_type()
            text = _part_text(part)
            if content_type == "text/plain" and text:
                plain_parts = plain_parts + [text]
            elif content_type == "text/html" and text:
                html_parts = html_parts + [text]
    else:
        text = _part_text(message)
        if message.get_content_type() == "text/html":
            html_parts = html_parts + ([text] if text else [])
        else:
            plain_parts = plain_parts + ([text] if text else [])

    return _RawEmail(
        uid=uid,
        subject=_decode_mime_text(message.get("Subject", "")),
        sender=_decode_mime_text(message.get("From", "")),
        date=str(message.get("Date", "")),
        plain_body="\n\n".join(plain_parts) if plain_parts else None,
        html_body="\n\n".join(html_parts) if html_parts else None,
        attachment_names=names,
    )


def _part_text(part: _Message) -> str:
    payload = part.get_payload(decode=True)
    if not isinstance(payload, bytes):
        raw = part.get_payload()
        return raw if isinstance(raw, str) else ""
    charset = part.get_content_charset() or "utf-8"
    return payload.decode(charset, errors="replace")


def _decode_mime_text(value: str) -> str:
    if not value:
        return ""
    try:
        return str(_make_header(_decode_header(value)))
    except (LookupError, UnicodeError, ValueError):
        return value
