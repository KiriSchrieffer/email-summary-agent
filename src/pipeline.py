from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .file_writer import write_markdown
from .local_mail_reader import fetch_local_emails
from .mail_normalizer import normalize_email
from .mail_reader import fetch_unread_emails
from .markdown_builder import build_markdown
from .models import AppConfig
from .summarizer import summarize_email


StatusCallback = Callable[[str], None]


@dataclass(frozen=True)
class PipelineResult:
    output_path: Path
    email_count: int
    summary_count: int
    failure_count: int


def run_pipeline(
    config: AppConfig,
    status: StatusCallback | None = None,
    project_root: str | Path | None = None,
) -> PipelineResult:
    report = status or _ignore_status

    if config.input.mode == "local_eml":
        report("Reading local test email folder...")
        raw_emails = fetch_local_emails(config, project_root)
        report(f"Found {len(raw_emails)} local test emails.")
    else:
        report("Connecting to mailbox in read-only mode...")
        raw_emails = fetch_unread_emails(config)
        report("Connected to mailbox in read-only mode.")
        report(f"Found {len(raw_emails)} unread emails.")

    normalized = [normalize_email(email, config) for email in raw_emails]
    summaries = []
    for index, email in enumerate(normalized, start=1):
        report(f"Summarizing email {index}/{len(normalized)}: {email.subject or '(no subject)'}")
        summaries.append(summarize_email(email, config))

    failure_count = sum(1 for item in summaries if item.failed)
    report(f"Summarized {len(summaries)} emails.")
    if failure_count:
        report(f"LLM failures: {failure_count}")

    markdown = build_markdown(summaries)
    output_path = write_markdown(markdown, config)
    report(f"Markdown summary written to: {output_path}")

    return PipelineResult(
        output_path=output_path,
        email_count=len(raw_emails),
        summary_count=len(summaries),
        failure_count=failure_count,
    )


def _ignore_status(_: str) -> None:
    return None
