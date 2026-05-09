from __future__ import annotations

from dataclasses import dataclass


ALLOWED_IMPORTANCE = {"high", "normal", "low", "unknown"}
ALLOWED_CATEGORY = {"important", "normal", "notification", "marketing", "unknown"}


@dataclass(frozen=True)
class InputConfig:
    mode: str
    test_folder: str | None


@dataclass(frozen=True)
class EmailConfig:
    imap_host: str
    imap_port: int
    username: str
    password: str
    mailbox: str
    max_unread: int


@dataclass(frozen=True)
class LlmConfig:
    endpoint: str
    model: str
    temperature: float
    max_tokens: int
    timeout_seconds: int


@dataclass(frozen=True)
class LlamaServerConfig:
    executable_path: str
    model_path: str
    host: str
    port: int
    context_size: int


@dataclass(frozen=True)
class SummaryConfig:
    language: str
    max_email_chars: int


@dataclass(frozen=True)
class OutputConfig:
    folder: str
    filename_prefix: str


@dataclass(frozen=True)
class AppConfig:
    input: InputConfig
    email: EmailConfig
    llm: LlmConfig
    llm_server: LlamaServerConfig
    summary: SummaryConfig
    output: OutputConfig


@dataclass(frozen=True)
class RawEmail:
    uid: str
    subject: str
    sender: str
    date: str
    plain_body: str | None
    html_body: str | None
    attachment_names: list[str]


@dataclass(frozen=True)
class NormalizedEmail:
    uid: str
    subject: str
    sender: str
    date: str
    body_text: str
    attachment_names: list[str]
    was_truncated: bool


@dataclass(frozen=True)
class EmailSummary:
    uid: str
    subject: str
    sender: str
    date: str
    summary: str
    importance: str
    action_items: list[str]
    category: str
    was_truncated: bool
    attachment_names: list[str]
    failed: bool = False
