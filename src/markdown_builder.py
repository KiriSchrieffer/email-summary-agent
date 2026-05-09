from __future__ import annotations

from datetime import datetime

from .models import EmailSummary


def build_markdown(summaries: list[EmailSummary], generated_at: datetime | None = None) -> str:
    timestamp = (generated_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")
    lines = [
        "# 未读邮件总结",
        "",
        f"生成时间: {timestamp}",
        "",
        f"处理邮件数量: {len(summaries)}",
        "",
        "> 本文档由本地只读邮件总结工具生成。工具不会修改、删除、归档、标记或发送任何邮件。",
        "",
    ]

    failure_count = sum(1 for item in summaries if item.failed)
    if failure_count:
        lines.extend([f"> LLM 总结失败数量: {failure_count}", ""])

    if any(item.was_truncated for item in summaries):
        lines.extend(["> 警告: 部分邮件正文过长，已在总结前截断。", ""])

    lines.append("---")
    lines.append("")

    if not summaries:
        lines.extend(["当前没有未读邮件。", ""])
        return "\n".join(lines)

    groups = [
        ("高优先级邮件", lambda item: item.importance == "high"),
        ("普通邮件", lambda item: item.importance in {"normal", "unknown"} and item.category not in {"notification", "marketing"}),
        ("通知 / 营销 / 可能无需处理", lambda item: item.importance == "low" or item.category in {"notification", "marketing"}),
    ]

    rendered_ids: set[str] = set()
    for title, predicate in groups:
        items = [item for item in summaries if predicate(item) and item.uid not in rendered_ids]
        if not items:
            continue
        lines.extend([f"## {title}", ""])
        for index, item in enumerate(items, start=1):
            rendered_ids.add(item.uid)
            _append_summary(lines, index, item)

    remaining = [item for item in summaries if item.uid not in rendered_ids]
    if remaining:
        lines.extend(["## 其他邮件", ""])
        for index, item in enumerate(remaining, start=1):
            _append_summary(lines, index, item)

    return "\n".join(lines)


def _append_summary(lines: list[str], index: int, item: EmailSummary) -> None:
    lines.extend(
        [
            f"### {index}. {_safe_text(item.subject, '(无主题)')}",
            "",
            f"- 发件人: {_safe_text(item.sender, '(未知)')}",
            f"- 时间: {_safe_text(item.date, '(未知)')}",
            f"- 分类: {_safe_text(item.category, 'unknown')}",
            f"- 重要程度: {_safe_text(item.importance, 'unknown')}",
            f"- 摘要: {_safe_text(item.summary, 'LLM 总结失败，请人工查看原邮件。')}",
            "- 行动项:",
        ]
    )
    for action in item.action_items or ["无明确行动项"]:
        lines.append(f"  - {_safe_text(action, '无明确行动项')}")

    lines.append("- 附件:")
    for attachment in item.attachment_names or ["无"]:
        lines.append(f"  - {_safe_text(attachment, '无')}")
    if item.was_truncated:
        lines.append("- 截断: 是")
    lines.extend(["", "---", ""])


def _safe_text(value: str, fallback: str) -> str:
    stripped = (value or "").strip()
    return stripped if stripped else fallback
