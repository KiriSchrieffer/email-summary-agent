from __future__ import annotations

from datetime import datetime
from pathlib import Path
import uuid

import pytest

from src.file_writer import write_markdown, write_markdown_named
from src.models import AppConfig, EmailConfig, InputConfig, LlamaServerConfig, LlmConfig, OutputConfig, SummaryConfig


def _config(output_folder: str, prefix: str = "unread_email_summary") -> AppConfig:
    return AppConfig(
        input=InputConfig("local_eml", "test_emails"),
        email=EmailConfig("imap.example.com", 993, "user", "password", "INBOX", 30),
        llm=LlmConfig("http://localhost:8080/v1/chat/completions", "qwen3-4b", 0.2, 600, 120),
        llm_server=LlamaServerConfig("", "", "127.0.0.1", 8080, 8192),
        summary=SummaryConfig("Chinese", 8000),
        output=OutputConfig(output_folder, prefix),
    )


def _workspace_tmp() -> Path:
    base = Path(__file__).resolve().parents[1] / "outputs" / "test_scratch"
    path = base / uuid.uuid4().hex
    path.mkdir(parents=True, exist_ok=False)
    return path


def _cleanup(path: Path) -> None:
    root = (Path(__file__).resolve().parents[1] / "outputs" / "test_scratch").resolve()
    target = path.resolve()
    if target.is_relative_to(root) and target.exists():
        for child in target.glob("*"):
            try:
                child.unlink()
            except OSError:
                pass
        try:
            target.rmdir()
        except OSError:
            pass


def test_writes_markdown_file_to_configured_folder() -> None:
    work_dir = _workspace_tmp()
    try:
        path = write_markdown("hello", _config(str(work_dir)), datetime(2026, 5, 8, 10, 30, 0))

        assert path.parent == work_dir.resolve()
        assert path.name == "unread_email_summary_2026-05-08_103000.md"
        assert path.read_text(encoding="utf-8") == "hello"
    finally:
        _cleanup(work_dir)


def test_rejects_path_traversal() -> None:
    work_dir = _workspace_tmp()
    try:
        with pytest.raises(ValueError, match="inside"):
            write_markdown_named("hello", work_dir, "../escape.md")
    finally:
        _cleanup(work_dir)


def test_does_not_overwrite_existing_file() -> None:
    work_dir = _workspace_tmp()
    try:
        existing = work_dir / "summary.md"
        existing.write_text("old", encoding="utf-8")

        path = write_markdown_named("new", work_dir, "summary.md")

        assert path.name == "summary_1.md"
        assert existing.read_text(encoding="utf-8") == "old"
        assert path.read_text(encoding="utf-8") == "new"
    finally:
        _cleanup(work_dir)


def test_rejects_non_markdown_filename() -> None:
    work_dir = _workspace_tmp()
    try:
        with pytest.raises(ValueError, match=".md"):
            write_markdown_named("hello", work_dir, "summary.txt")
    finally:
        _cleanup(work_dir)


def test_fails_if_output_folder_does_not_exist() -> None:
    work_dir = _workspace_tmp()
    missing = work_dir / "missing"

    try:
        with pytest.raises(ValueError, match="does not exist"):
            write_markdown("hello", _config(str(missing)))
    finally:
        _cleanup(work_dir)
