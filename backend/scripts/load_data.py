"""Load the CSVs, then run the first segmentation and evaluation."""
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import ROOT_DIR  # noqa: E402
from app.database.loader import load_csvs  # noqa: E402
from app.database.session import get_engine  # noqa: E402
from app.services import evaluation_service, segmentation_service  # noqa: E402


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    engine = get_engine()
    counts = load_csvs(engine, ROOT_DIR / "data")
    segmentation = segmentation_service.run_and_store(engine)
    results = evaluation_service.run_and_store(engine)
    print(f"Loaded: {counts}")
    print(f"Segmented {segmentation['customers_segmented']:,} customers "
          f"(silhouette {segmentation['silhouette_score']:.2f})")
    for r in results:
        print(f"  {r['campaign_name']:<34} {r['savings_pct']:6.2f}%  {r['verdict']}")


if __name__ == "__main__":
    main()
