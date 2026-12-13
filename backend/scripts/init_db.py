"""Create (or reset) the ImpactLens tables."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database.loader import init_schema  # noqa: E402
from app.database.session import get_engine  # noqa: E402


def main() -> None:
    engine = get_engine()
    init_schema(engine)
    print(f"Schema created in database '{engine.url.database}'")


if __name__ == "__main__":
    main()
