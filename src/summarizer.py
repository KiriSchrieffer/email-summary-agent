from __future__ import annotations

import json
import re
from typing import Any

import requests

from .models import ALLOWED_CATEGORY, ALLOWED_IMPORTANCE, AppConfig, EmailSummary, NormalizedEmail


SYSTEM_PROMPT = """You are a read-only email summarization assistant.
You only summarize the provided email content.
You must not invent information.
You must not suggest sending, deleting, archiving, moving, labeling, or marking emails as read.
If no action item is explicitly present, write "无明确行动项".
Output must be concise Chinese."""


def summarize_email(email: NormalizedEmail, config: AppConfig) -> EmailSummary:
    payload = {
        "model": config.llm.model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": _build_user_prompt(email)},
        ],
        "temperature": config.llm.temperature,
        "max_tokens": config.llm.max_tokens,
    }

    try:
        response = requests.post(config.llm.endpoint, json=payload, timeout=config.llm.timeout_seconds)
        response.raise_for_status()
        body = response.json()
        content = _extract_content(body)
        parsed = _parse_summary_json(content)
        return EmailSummary(
            uid=email.uid,
            subject=email.subject,
            sender=email.sender,
            date=email.date,
            summary=parsed["summary"],
            importance=parsed["importance"],
            action_items=parsed["action_items"],
            category=parsed["category"],
            was_truncated=email.was_truncated,
            attachment_names=list(email.attachment_names),
            failed=False,
        )
    except Exception:
        return _failure_summary(email)


def _build_user_prompt(email: NormalizedEmail) -> str:
    attachment_names = ", ".join(email.attachment_names) if email.attachment_names else "无"
    return f"""请总结下面这封未读邮件。
要求:
1. 使用中文。
2. 不要编造邮件中没有的信息。
3. 提取核心内容。
4. 提取明确行动项。
5. 判断重要程度: high / normal / low / unknown。
6. 判断分类: important / normal / notification / marketing / unknown。
7. 如果没有明确行动项，写“无明确行动项”。

邮件元数据:
Subject: {email.subject}
From: {email.sender}
Date: {email.date}
Attachments: {attachment_names}
Was Truncated: {email.was_truncated}

邮件正文:
{email.body_text}

请按以下 JSON 格式输出，不要输出额外解释:

{{
  "summary": "...",
  "importance": "normal",
  "category": "normal",
  "action_items": ["..."]
}}"""


def _extract_content(response_body: dict[str, Any]) -> str:
    choices = response_body.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ValueError("Missing choices in LLM response")
    message = choices[0].get("message")
    if not isinstance(message, dict):
        raise ValueError("Missing message in LLM response")
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Missing content in LLM response")
    return content.strip()


def _parse_summary_json(content: str) -> dict[str, Any]:
    cleaned = _strip_code_fence(content)
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "summary": content,
            "importance": "unknown",
            "category": "unknown",
            "action_items": ["解析失败，请人工查看"],
        }

    summary = data.get("summary")
    importance = data.get("importance")
    category = data.get("category")
    action_items = data.get("action_items")

    if not isinstance(summary, str) or not summary.strip():
        summary = "LLM 总结失败，请人工查看原邮件。"
    if importance not in ALLOWED_IMPORTANCE:
        importance = "unknown"
    if category not in ALLOWED_CATEGORY:
        category = "unknown"
    if not isinstance(action_items, list):
        action_items = ["无明确行动项"]
    action_items = [str(item).strip() for item in action_items if str(item).strip()]
    if not action_items:
        action_items = ["无明确行动项"]

    return {
        "summary": summary.strip(),
        "importance": importance,
        "category": category,
        "action_items": action_items,
    }


def _strip_code_fence(content: str) -> str:
    match = re.fullmatch(r"\s*```(?:json)?\s*(.*?)\s*```\s*", content, re.DOTALL)
    return match.group(1).strip() if match else content.strip()


def _failure_summary(email: NormalizedEmail) -> EmailSummary:
    return EmailSummary(
        uid=email.uid,
        subject=email.subject,
        sender=email.sender,
        date=email.date,
        summary="LLM 总结失败，请人工查看原邮件。",
        importance="unknown",
        action_items=["请人工查看"],
        category="unknown",
        was_truncated=email.was_truncated,
        attachment_names=list(email.attachment_names),
        failed=True,
    )
