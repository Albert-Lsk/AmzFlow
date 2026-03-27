from models import Competitor


def build_search_export_payload(
    record_id: str,
    keyword: str,
    saved_at: str,
    competitors: list[Competitor],
    input_mode: str = "keyword",
    target_product: Competitor | None = None,
) -> dict:
    return {
        "record_id": record_id,
        "keyword": keyword,
        "saved_at": saved_at,
        "input_mode": input_mode,
        "target_product": target_product.model_dump() if target_product else None,
        "competitor_count": len(competitors),
        "highlights": [
            {
                "id": competitor.id,
                "title": competitor.title,
                "price": competitor.price,
                "rating": competitor.rating,
                "review_count": competitor.review_count,
                "top_features": competitor.features[:3],
                "product_url": competitor.product_url,
            }
            for competitor in competitors
        ],
    }


def build_copy_export_payload(
    record_id: str,
    keyword: str,
    generated_at: str,
    source_listings_file: str,
    output_file: str,
    style: str,
    input_mode: str,
    copy_payload: dict,
) -> dict:
    return {
        "record_id": record_id,
        "keyword": keyword,
        "generated_at": generated_at,
        "mode": "template",
        "source_listings_file": source_listings_file,
        "output_file": output_file,
        "style": style,
        "input_mode": input_mode,
        "copy": copy_payload,
    }


def build_image_brief_export_payload(
    record_id: str,
    keyword: str,
    generated_at: str,
    source_listings_file: str,
    output_file: str,
    brief_payload: dict,
    source_copy_file: str | None = None,
) -> dict:
    return {
        "record_id": record_id,
        "keyword": keyword,
        "generated_at": generated_at,
        "mode": "template",
        "source_listings_file": source_listings_file,
        "source_copy_file": source_copy_file,
        "output_file": output_file,
        "brief": brief_payload,
    }
