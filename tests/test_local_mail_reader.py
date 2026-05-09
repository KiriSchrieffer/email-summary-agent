from __future__ import annotations

from pathlib import Path

import pytest

from src.local_mail_reader import fetch_local_emails
from src.models import AppConfig, EmailConfig, InputConfig, LlamaServerConfig, LlmConfig, OutputConfig, SummaryConfig


def _config(test_folder: str) -> AppConfig:
    return AppConfig(
        input=InputConfig("local_eml", test_folder),
        email=EmailConfig("imap.example.com", 993, "user", "", "INBOX", 30),
        llm=LlmConfig("http://localhost:8080/v1/chat/completions", "qwen3-4b", 0.2, 600, 120),
        llm_server=LlamaServerConfig("", "", "127.0.0.1", 8080, 8192),
        summary=SummaryConfig("Chinese", 8000),
        output=OutputConfig("outputs", "unread_email_summary"),
    )


def test_reads_local_eml_files_from_project_folder() -> None:
    root = Path(__file__).resolve().parents[1]

    emails = fetch_local_emails(_config("test_emails"), root)

    assert len(emails) >= 2
    assert {email.uid for email in emails} >= {"sample_plain.eml", "sample_html.eml"}
    assert all(email.uid.endswith(".eml") for email in emails)
    assert all(email.subject for email in emails)
    assert all(email.plain_body or email.html_body for email in emails)


def test_rejects_local_folder_outside_project() -> None:
    root = Path(__file__).resolve().parents[1]

    with pytest.raises(ValueError, match="inside"):
        fetch_local_emails(_config(str(root.parent)), root)
