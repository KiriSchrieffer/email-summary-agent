from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .models import AppConfig


def write_markdown(content: str, config: AppConfig, generated_at: datetime | None = None) -> Path:
    output_dir = Path(config.output.folder).expanduser().resolve()
    if not output_dir.is_dir():
        raise ValueError(f"Output folder does not exist: {output_dir}")

    timestamp = (generated_at or datetime.now()).strftime("%Y-%m-%d_%H%M%S")
    filename = f"{config.output.filename_prefix}_{timestamp}.md"
    return write_markdown_named(content, output_dir, filename)


def write_markdown_named(content: str, output_dir: str | Path, filename: str) -> Path:
    base_dir = Path(output_dir).expanduser().resolve()
    if not base_dir.is_dir():
        raise ValueError(f"Output folder does not exist: {base_dir}")

    candidate = (base_dir / filename).resolve()
    if candidate.suffix.lower() != ".md":
        raise ValueError("Only .md files may be written")
    if not candidate.is_relative_to(base_dir):
        raise ValueError("Output path must stay inside the configured output folder")

    while True:
        final_path = _deduplicate_path(candidate)
        try:
            with final_path.open("x", encoding="utf-8") as file:
                file.write(content)
            return final_path
        except FileExistsError:
            candidate = final_path


def _deduplicate_path(path: Path) -> Path:
    if not path.exists():
        return path

    stem = path.stem
    suffix = path.suffix
    parent = path.parent
    counter = 1
    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            return candidate
        counter += 1
