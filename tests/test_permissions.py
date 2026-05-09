from __future__ import annotations

import ast
from pathlib import Path

import src.mail_reader as mail_reader


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
FORBIDDEN_FUNCTION_NAMES = {
    "delete_email",
    "archive_email",
    "move_email",
    "send_email",
    "reply_email",
    "forward_email",
    "mark_as_read",
    "create_draft",
    "apply_label",
}


def test_mail_reader_exposes_only_fetch_unread_emails() -> None:
    public = [name for name in dir(mail_reader) if not name.startswith("_")]

    assert "fetch_unread_emails" in public
    assert not (FORBIDDEN_FUNCTION_NAMES & set(public))


def test_no_forbidden_mailbox_mutation_functions_exist() -> None:
    discovered: set[str] = set()
    for source_path in SRC.glob("*.py"):
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                discovered.add(node.name)

    assert not (FORBIDDEN_FUNCTION_NAMES & discovered)


def test_mail_reader_source_does_not_call_forbidden_imap_operations() -> None:
    source = (SRC / "mail_reader.py").read_text(encoding="utf-8").lower()
    forbidden_calls = [".store(", ".expunge(", ".copy(", ".move(", ".append("]
    forbidden_literals = ['"store"', '"expunge"', '"copy"', '"move"', '"append"']

    for token in forbidden_calls + forbidden_literals:
        assert token not in source

    assert "readonly=true" in source
    assert "body.peek[]" in source


def test_no_smtp_imports_exist() -> None:
    for source_path in SRC.glob("*.py"):
        tree = ast.parse(source_path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert alias.name.lower() != "smtplib"
            if isinstance(node, ast.ImportFrom):
                assert (node.module or "").lower() != "smtplib"
