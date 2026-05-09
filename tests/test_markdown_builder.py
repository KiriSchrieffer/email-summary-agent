from __future__ import annotations

from datetime import datetime

from src.markdown_builder import build_markdown
from src.models import EmailSummary


def _summary(
    uid: str = "1",
    subject: str = "Subject",
    importance: str = "normal",
    category: str = "normal",
    failed: bool = False,
    was_truncated: bool = False,
) -> EmailSummary:
    return EmailSummary(
        uid=uid,
        subject=subject,
        sender="alice@example.com",
        date="2026-05-08",
        summary="这是摘要。",
        importance=importance,
        action_items=["无明确行动项"],
        category=category,
        was_truncated=was_truncated,
        attachment_names=["file.pdf"],
        failed=failed,
    )


def test_empty_email_list_generates_valid_markdown() -> None:
    markdown = build_markdown([], datetime(2026, 5, 8, 10, 30, 0))

    assert "# 未读邮件总结" in markdown
    assert "生成时间: 2026-05-08 10:30:00" in markdown
    assert "处理邮件数量: 0" in markdown
    assert "当前没有未读邮件。" in markdown


def test_one_normal_summary_contains_required_fields() -> None:
    markdown = build_markdown([_summary()], datetime(2026, 5, 8, 10, 30, 0))

    assert "## 普通邮件" in markdown
    assert "### 1. Subject" in markdown
    assert "- 发件人: alice@example.com" in markdown
    assert "- 时间: 2026-05-08" in markdown
    assert "- 分类: normal" in markdown
    assert "- 重要程度: normal" in markdown
    assert "- 摘要: 这是摘要。" in markdown
    assert "  - file.pdf" in markdown


def test_multiple_summaries_grouped_by_importance() -> None:
    markdown = build_markdown(
        [
            _summary(uid="1", subject="High", importance="high", category="important"),
            _summary(uid="2", subject="Notice", importance="low", category="notification"),
        ]
    )

    assert "## 高优先级邮件" in markdown
    assert "### 1. High" in markdown
    assert "## 通知 / 营销 / 可能无需处理" in markdown
    assert "### 1. Notice" in markdown


def test_failed_and_truncated_warning_rendering() -> None:
    markdown = build_markdown([_summary(failed=True, was_truncated=True)])

    assert "LLM 总结失败数量: 1" in markdown
    assert "部分邮件正文过长" in markdown
    assert "- 截断: 是" in markdown
