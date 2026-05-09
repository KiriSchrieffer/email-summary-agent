from __future__ import annotations

from src.mail_normalizer import normalize_email
from src.models import AppConfig, EmailConfig, InputConfig, LlamaServerConfig, LlmConfig, OutputConfig, RawEmail, SummaryConfig


def _config(max_email_chars: int = 8000) -> AppConfig:
    return AppConfig(
        input=InputConfig("local_eml", "test_emails"),
        email=EmailConfig("imap.example.com", 993, "user", "password", "INBOX", 30),
        llm=LlmConfig("http://localhost:8080/v1/chat/completions", "qwen3-4b", 0.2, 600, 120),
        llm_server=LlamaServerConfig("", "", "127.0.0.1", 8080, 8192),
        summary=SummaryConfig("Chinese", max_email_chars),
        output=OutputConfig("outputs", "unread_email_summary"),
    )


def test_plain_text_email_normalization() -> None:
    raw = RawEmail(
        uid="1",
        subject="  Weekly   Update ",
        sender=" Alice   <alice@example.com> ",
        date=" Fri, 8 May 2026 ",
        plain_body=" Hello,\r\n\r\n\r\n Please   review\tthis. ",
        html_body=None,
        attachment_names=[],
    )

    normalized = normalize_email(raw, _config())

    assert normalized.subject == "Weekly Update"
    assert normalized.sender == "Alice <alice@example.com>"
    assert normalized.body_text == "Hello,\n\nPlease review this."
    assert normalized.was_truncated is False


def test_html_only_email_conversion() -> None:
    raw = RawEmail(
        uid="2",
        subject="HTML",
        sender="sender@example.com",
        date="today",
        plain_body=None,
        html_body="<html><body><style>.x{}</style><h1>Hello</h1><p>World</p><script>x()</script></body></html>",
        attachment_names=[],
    )

    normalized = normalize_email(raw, _config())

    assert "Hello" in normalized.body_text
    assert "World" in normalized.body_text
    assert "script" not in normalized.body_text


def test_long_email_truncation() -> None:
    raw = RawEmail(
        uid="3",
        subject="Long",
        sender="sender@example.com",
        date="today",
        plain_body="abcdef",
        html_body=None,
        attachment_names=[],
    )

    normalized = normalize_email(raw, _config(max_email_chars=3))

    assert normalized.body_text == "abc"
    assert normalized.was_truncated is True


def test_attachment_filename_preservation() -> None:
    raw = RawEmail(
        uid="4",
        subject="Files",
        sender="sender@example.com",
        date="today",
        plain_body="See files.",
        html_body=None,
        attachment_names=["invoice.pdf", "notes.txt"],
    )

    normalized = normalize_email(raw, _config())

    assert normalized.attachment_names == ["invoice.pdf", "notes.txt"]
