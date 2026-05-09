from __future__ import annotations

from src.config_loader import load_config
from src.pipeline import run_pipeline


def main() -> None:
    try:
        config = load_config("config.yaml")
    except Exception as exc:
        print(f"Config error: {exc}")
        raise SystemExit(1) from exc
    print("Loaded config.")

    try:
        result = run_pipeline(config, print)
    except Exception as exc:
        print(f"Pipeline failed: {exc}")
        raise SystemExit(1) from exc
    print("Done.")
    print(result.output_path)


if __name__ == "__main__":
    main()
