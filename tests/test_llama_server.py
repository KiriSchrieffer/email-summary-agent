from __future__ import annotations

from pathlib import Path
import uuid

import pytest

from src.llama_server import build_llama_server_args
from src.models import LlamaServerConfig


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


def test_build_llama_server_args_uses_argument_list() -> None:
    work_dir = _workspace_tmp()
    executable = work_dir / "llama-server.exe"
    model = work_dir / "model.gguf"
    executable.write_text("", encoding="utf-8")
    model.write_text("", encoding="utf-8")

    try:
        args = build_llama_server_args(
            LlamaServerConfig(
                executable_path=str(executable),
                model_path=str(model),
                host="127.0.0.1",
                port=8080,
                context_size=8192,
            )
        )

        assert args == [
            str(executable.resolve()),
            "-m",
            str(model.resolve()),
            "--host",
            "127.0.0.1",
            "--port",
            "8080",
            "-c",
            "8192",
        ]
    finally:
        _cleanup(work_dir)


def test_build_llama_server_args_rejects_non_local_host() -> None:
    work_dir = _workspace_tmp()
    executable = work_dir / "llama-server.exe"
    model = work_dir / "model.gguf"
    executable.write_text("", encoding="utf-8")
    model.write_text("", encoding="utf-8")

    try:
        with pytest.raises(ValueError, match="host"):
            build_llama_server_args(
                LlamaServerConfig(
                    executable_path=str(executable),
                    model_path=str(model),
                    host="0.0.0.0",
                    port=8080,
                    context_size=8192,
                )
            )
    finally:
        _cleanup(work_dir)
