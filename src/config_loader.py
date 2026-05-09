from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import yaml

from .models import AppConfig, EmailConfig, InputConfig, LlamaServerConfig, LlmConfig, OutputConfig, SummaryConfig


def load_config(config_path: str | Path = "config.yaml") -> AppConfig:
    path = Path(config_path)
    with path.open("r", encoding="utf-8") as file:
        raw = yaml.safe_load(file) or {}

    input_section = raw.get("input", {})
    if input_section is None:
        input_section = {}
    if not isinstance(input_section, dict):
        raise ValueError("Missing or invalid config section: input")
    input_mode = str(input_section.get("mode", "imap")).strip()
    if input_mode not in {"imap", "local_eml"}:
        raise ValueError("input.mode must be either 'imap' or 'local_eml'")
    test_folder = input_section.get("test_folder")
    if test_folder is not None and not isinstance(test_folder, str):
        raise ValueError("input.test_folder must be a string")
    if input_mode == "local_eml":
        if not test_folder:
            raise ValueError("input.test_folder is required when input.mode is local_eml")
        _validate_local_test_folder(path.parent, test_folder)

    email_section = _require_mapping(raw, "email")
    llm_section = _require_mapping(raw, "llm")
    llm_server_section = raw.get("llm_server", {})
    if llm_server_section is None:
        llm_server_section = {}
    if not isinstance(llm_server_section, dict):
        raise ValueError("Missing or invalid config section: llm_server")
    summary_section = _require_mapping(raw, "summary")
    output_section = _require_mapping(raw, "output")

    password = ""
    if input_mode == "imap":
        password_env_var = _require_str(email_section, "password_env_var")
        password = os.environ.get(password_env_var)
        if not password:
            raise ValueError(f"Missing email password environment variable: {password_env_var}")

    output_folder = _resolve_config_path(path.parent, _require_str(output_section, "folder"))
    if not output_folder.is_dir():
        raise ValueError(f"Output folder does not exist: {output_folder}")

    endpoint = _require_str(llm_section, "endpoint")
    if not _is_local_endpoint(endpoint):
        raise ValueError("LLM endpoint must be local, for example http://localhost:8080/v1/chat/completions")

    return AppConfig(
        input=InputConfig(
            mode=input_mode,
            test_folder=test_folder,
        ),
        email=EmailConfig(
            imap_host=_require_str(email_section, "imap_host"),
            imap_port=_require_int(email_section, "imap_port"),
            username=_require_str(email_section, "username"),
            password=password,
            mailbox=_require_str(email_section, "mailbox"),
            max_unread=_require_int(email_section, "max_unread"),
        ),
        llm=LlmConfig(
            endpoint=endpoint,
            model=_require_str(llm_section, "model"),
            temperature=float(_require_number(llm_section, "temperature")),
            max_tokens=_require_int(llm_section, "max_tokens"),
            timeout_seconds=_require_int(llm_section, "timeout_seconds"),
        ),
        llm_server=LlamaServerConfig(
            executable_path=str(llm_server_section.get("executable_path", "")),
            model_path=str(llm_server_section.get("model_path", "")),
            host=str(llm_server_section.get("host", "127.0.0.1")),
            port=int(llm_server_section.get("port", 8080)),
            context_size=int(llm_server_section.get("context_size", 8192)),
        ),
        summary=SummaryConfig(
            language=_require_str(summary_section, "language"),
            max_email_chars=_require_int(summary_section, "max_email_chars"),
        ),
        output=OutputConfig(
            folder=str(output_folder),
            filename_prefix=_require_str(output_section, "filename_prefix"),
        ),
    )


def _require_mapping(data: dict[str, Any], key: str) -> dict[str, Any]:
    value = data.get(key)
    if not isinstance(value, dict):
        raise ValueError(f"Missing or invalid config section: {key}")
    return value


def _require_str(data: dict[str, Any], key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing or invalid string config value: {key}")
    return value


def _require_int(data: dict[str, Any], key: str) -> int:
    value = data.get(key)
    if not isinstance(value, int):
        raise ValueError(f"Missing or invalid integer config value: {key}")
    return value


def _require_number(data: dict[str, Any], key: str) -> int | float:
    value = data.get(key)
    if not isinstance(value, (int, float)):
        raise ValueError(f"Missing or invalid numeric config value: {key}")
    return value


def _is_local_endpoint(endpoint: str) -> bool:
    return endpoint.startswith("http://localhost:") or endpoint.startswith("http://127.0.0.1:")


def _validate_local_test_folder(config_dir: Path, folder: str) -> None:
    base_dir = config_dir.resolve()
    test_dir = _resolve_config_path(base_dir, folder)
    if not test_dir.is_dir():
        raise ValueError(f"Local test email folder does not exist: {test_dir}")
    if not test_dir.is_relative_to(base_dir):
        raise ValueError("Local test email folder must stay inside the project folder")


def _resolve_config_path(config_dir: Path, raw_path: str) -> Path:
    path = Path(raw_path).expanduser()
    if not path.is_absolute():
        path = config_dir / path
    return path.resolve()
