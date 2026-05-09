from __future__ import annotations

import re

from bs4 import BeautifulSoup

from .models import AppConfig, NormalizedEmail, RawEmail


def normalize_email(email: RawEmail, config: AppConfig) -> NormalizedEmail:
    source_text = email.plain_body if email.plain_body and email.plain_body.strip() else _html_to_text(email.html_body)
    body_text = _normalize_whitespace(source_text)
    max_chars = config.summary.max_email_chars
    was_truncated = len(body_text) > max_chars
    if was_truncated:
        body_text = body_text[:max_chars].rstrip()

    return NormalizedEmail(
        uid=email.uid,
        subject=_normalize_inline(email.subject),
        sender=_normalize_inline(email.sender),
        date=_normalize_inline(email.date),
        body_text=body_text,
        attachment_names=list(email.attachment_names),
        was_truncated=was_truncated,
    )


def _html_to_text(html_body: str | None) -> str:
    if not html_body:
        return ""
    soup = BeautifulSoup(html_body, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text("\n")


def _normalize_whitespace(text: str) -> str:
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    joined = "\n".join(lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def _normalize_inline(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip()
