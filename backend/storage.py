import json
import re
from datetime import datetime, timezone
from pathlib import Path

from export_service import build_copy_export_payload, build_search_export_payload
from models import Competitor, CopyContent, CopyMeta, SearchResultMeta

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
LISTINGS_DIR = DATA_DIR / "listings"
OUTPUTS_DIR = DATA_DIR / "outputs"


def _slugify_keyword(keyword: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", keyword.strip().lower()).strip("-")
    return slug or "keyword"


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def persist_search_artifacts(
    keyword: str,
    num_competitors: int,
    competitors: list[Competitor],
    input_mode: str = "keyword",
    target_product: Competitor | None = None,
    base_dir: Path | None = None,
) -> SearchResultMeta:
    root_dir = base_dir or PROJECT_ROOT
    listings_dir = root_dir / "data" / "listings"
    outputs_dir = root_dir / "data" / "outputs"

    saved_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    record_id = f"{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}_{_slugify_keyword(keyword)}"

    listings_relative_path = Path("data/listings") / f"{record_id}.json"
    outputs_relative_path = Path("data/outputs") / f"{record_id}.json"

    listings_payload = {
        "record_id": record_id,
        "keyword": keyword,
        "saved_at": saved_at,
        "num_competitors": num_competitors,
        "input_mode": input_mode,
        "target_product": target_product.model_dump() if target_product else None,
        "competitors": [competitor.model_dump() for competitor in competitors],
    }
    export_payload = build_search_export_payload(
        record_id,
        keyword,
        saved_at,
        competitors,
        input_mode=input_mode,
        target_product=target_product,
    )

    _write_json(listings_dir / f"{record_id}.json", listings_payload)
    _write_json(outputs_dir / f"{record_id}.json", export_payload)

    return SearchResultMeta(
        record_id=record_id,
        keyword=keyword,
        saved_at=saved_at,
        num_competitors=num_competitors,
        input_mode=input_mode,
        target_asin=target_product.product_url.rsplit("/", 1)[-1] if target_product else None,
        total_competitors=len(competitors),
        listings_file=listings_relative_path.as_posix(),
        output_file=outputs_relative_path.as_posix(),
    )


def load_search_artifact(record_id: str, base_dir: Path | None = None) -> tuple[dict, str]:
    root_dir = base_dir or PROJECT_ROOT
    listings_path = root_dir / "data" / "listings" / f"{record_id}.json"
    if not listings_path.exists():
        raise FileNotFoundError(f"search artifact not found for record_id={record_id}")

    return _read_json(listings_path), Path("data/listings", f"{record_id}.json").as_posix()


def persist_copy_artifact(
    record_id: str,
    keyword: str,
    source_listings_file: str,
    copy: CopyContent,
    style: str,
    input_mode: str,
    base_dir: Path | None = None,
) -> CopyMeta:
    root_dir = base_dir or PROJECT_ROOT
    outputs_dir = root_dir / "data" / "outputs"
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    output_relative_path = Path("data/outputs") / f"{record_id}-copy.json"
    payload = build_copy_export_payload(record_id, keyword, generated_at, copy.model_dump())
    _write_json(outputs_dir / f"{record_id}-copy.json", payload)

    return CopyMeta(
        record_id=record_id,
        source_listings_file=source_listings_file,
        output_file=output_relative_path.as_posix(),
        generated_at=generated_at,
        mode="template",
        style=style,
        input_mode=input_mode,
    )
