from pathlib import Path

from exceptions import AppError
from models import (
    Competitor,
    CompetitorResponse,
    CopyContent,
    CopyMeta,
    HistoryRecordResponse,
    ImageBriefContent,
    ImageBriefMeta,
    SearchHistoryResponse,
    SearchResultMeta,
)
from storage import (
    list_search_history,
    load_copy_artifact,
    load_image_brief_artifact,
    load_search_artifact,
)


def get_search_history(limit: int = 12, base_dir: Path | None = None) -> SearchHistoryResponse:
    return SearchHistoryResponse(items=list_search_history(limit=limit, base_dir=base_dir))


def get_history_record(record_id: str, base_dir: Path | None = None) -> HistoryRecordResponse:
    try:
        artifact, listings_file = load_search_artifact(record_id, base_dir=base_dir)
    except FileNotFoundError as exc:
        raise AppError(
            status_code=404,
            code="SEARCH_RECORD_NOT_FOUND",
            message="未找到对应的历史搜索记录",
            details={"record_id": record_id},
        ) from exc

    target_product_payload = artifact.get("target_product")
    search_response = CompetitorResponse(
        input_mode=artifact.get("input_mode", "keyword"),
        target_product=Competitor(**target_product_payload) if target_product_payload else None,
        competitors=[Competitor(**item) for item in artifact.get("competitors", [])],
        meta=SearchResultMeta(
            record_id=artifact["record_id"],
            keyword=artifact["keyword"],
            saved_at=artifact["saved_at"],
            num_competitors=artifact.get("num_competitors", len(artifact.get("competitors", []))),
            input_mode=artifact.get("input_mode", "keyword"),
            target_asin=(target_product_payload or {}).get("product_url", "").split("/")[-1] or None,
            total_competitors=len(artifact.get("competitors", [])),
            listings_file=listings_file,
            output_file=f"data/outputs/{record_id}.json",
        ),
    )

    copy_content = None
    copy_meta = None
    try:
        copy_payload, copy_file = load_copy_artifact(record_id, base_dir=base_dir)
        copy_content = CopyContent(**copy_payload["copy"])
        copy_meta = CopyMeta(
            record_id=record_id,
            source_listings_file=copy_payload.get("source_listings_file", listings_file),
            output_file=copy_payload.get("output_file", copy_file),
            generated_at=copy_payload.get("generated_at", ""),
            mode=copy_payload.get("mode", "template"),
            style=copy_payload.get("style", copy_content.style),
            input_mode=copy_payload.get("input_mode", copy_content.input_mode),
        )
    except FileNotFoundError:
        pass

    image_brief = None
    image_meta = None
    try:
        image_payload, image_file = load_image_brief_artifact(record_id, base_dir=base_dir)
        image_brief = ImageBriefContent(**image_payload["brief"])
        image_meta = ImageBriefMeta(
            record_id=record_id,
            source_listings_file=image_payload.get("source_listings_file", listings_file),
            source_copy_file=image_payload.get("source_copy_file"),
            output_file=image_payload.get("output_file", image_file),
            generated_at=image_payload.get("generated_at", ""),
            mode=image_payload.get("mode", "template"),
        )
    except FileNotFoundError:
        pass

    return HistoryRecordResponse(
        search=search_response,
        copy_content=copy_content,
        copy_meta=copy_meta,
        image_brief=image_brief,
        image_meta=image_meta,
    )
