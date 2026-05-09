from __future__ import annotations

from email import message_from_binary_file as _message_from_binary_file
from email.header import decode_header as _decode_header
from email.header import make_header as _make_header
from email.message import Message as _Message
from email.policy import default as _default
from pathlib import Path as _Path

from .models import AppConfig as _AppConfig
from .models import RawEmail as _RawEmail


__all__ = ["fetch_local_emails"]


def fetch_local_emails(config: _AppConfig, project_root: str | _Path | None = None) -> list[_RawEmail]:
    if config.input.test_folder is None:
        raise ValueError("input.test_folder is required for local_eml mode")

    base_dir = _Path(project_root or ".").resolve()
    folder = _Path(config.input.test_folder).expanduser()
    if not folder.is_absolute():
        folder = base_dir / folder
    folder = folder.resolve()

    if not folder.is_dir():
        raise ValueError(f"Local test email folder does not exist: {folder}")
    if not folder.is_relative_to(base_dir):
        raise ValueError("Local test email folder must stay inside the project folder")

    emails: list[_RawEmail] = []
    for path in sorted(folder.glob("*.eml"))[: config.email.max_unread]:
        with path.open("rb") as file:
            message = _message_from_binary_file(file, policy=_default)
        emails = emails + [_to_raw_email(path.name, message)]
    return emails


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
