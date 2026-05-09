from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import requests

from .models import LlamaServerConfig


class LlamaServerManager:
    def __init__(self) -> None:
        self._process: subprocess.Popen[bytes] | None = None

    def is_running(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def start(self, config: LlamaServerConfig) -> None:
        if self.is_running():
            return
        args = build_llama_server_args(config)
        creationflags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
        self._process = subprocess.Popen(
            args,
            cwd=str(Path(config.executable_path).resolve().parent),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            shell=False,
            creationflags=creationflags,
        )

    def stop(self) -> None:
        if not self.is_running() or self._process is None:
            self._process = None
            return
        self._process.terminate()
        try:
            self._process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait(timeout=5)
        finally:
            self._process = None


def build_llama_server_args(config: LlamaServerConfig) -> list[str]:
    executable = Path(config.executable_path).expanduser().resolve()
    model = Path(config.model_path).expanduser().resolve()
    if not executable.is_file():
        raise ValueError(f"llama-server executable does not exist: {executable}")
    if not model.is_file():
        raise ValueError(f"Model file does not exist: {model}")
    if config.host not in {"127.0.0.1", "localhost"}:
        raise ValueError("llama-server host must be 127.0.0.1 or localhost")
    if config.port <= 0:
        raise ValueError("llama-server port must be greater than 0")
    if config.context_size <= 0:
        raise ValueError("llama-server context size must be greater than 0")
    return [
        str(executable),
        "-m",
        str(model),
        "--host",
        config.host,
        "--port",
        str(config.port),
        "-c",
        str(config.context_size),
    ]


def is_llama_server_ready(endpoint: str, timeout_seconds: int = 3) -> bool:
    base = endpoint.split("/v1/chat/completions", 1)[0].rstrip("/")
    try:
        response = requests.get(f"{base}/v1/models", timeout=timeout_seconds)
        return response.status_code == 200
    except requests.RequestException:
        return False
