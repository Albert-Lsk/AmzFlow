import logging
import re

from exceptions import AppError, ScraperConfigError, ScraperRequestError, ScraperResponseError
from models import Competitor, CompetitorRequest, CompetitorResponse
from scraper import scrape_amazon_competitors, scrape_single_product
from storage import persist_search_artifacts

logger = logging.getLogger(__name__)

ASIN_PATTERN = re.compile(r"^[A-Z0-9]{10}$")
STOPWORDS = {
    "a",
    "an",
    "and",
    "auto",
    "automatic",
    "battery",
    "board",
    "car",
    "for",
    "in",
    "inflation",
    "input",
    "of",
    "off",
    "on",
    "portable",
    "premium",
    "rechargeable",
    "sups",
    "the",
    "to",
    "type",
    "with",
}


def _detect_input_mode(keyword: str) -> str:
    return "asin" if ASIN_PATTERN.fullmatch(keyword.strip().upper()) else "keyword"


def _extract_asin(product_url: str) -> str | None:
    match = re.search(r"/dp/([A-Z0-9]{10})", str(product_url), flags=re.IGNORECASE)
    return match.group(1) if match else None


def _dedupe_competitors(competitors: list[Competitor], excluded_asin: str | None = None) -> list[Competitor]:
    deduped: list[Competitor] = []
    seen_asins: set[str] = set()

    for competitor in competitors:
        asin = _extract_asin(competitor.product_url)
        key = asin or competitor.title.strip().lower()
        if excluded_asin and asin == excluded_asin:
            continue
        if key in seen_asins:
            continue
        seen_asins.add(key)
        deduped.append(competitor)

    return deduped


def _split_target_product(asin: str, competitors: list[Competitor]) -> tuple[Competitor | None, list[Competitor]]:
    normalized_asin = asin.strip().upper()
    target_product: Competitor | None = None
    related_competitors: list[Competitor] = []

    for competitor in competitors:
        competitor_asin = _extract_asin(competitor.product_url)
        if competitor_asin == normalized_asin and target_product is None:
            target_product = competitor
            continue
        related_competitors.append(competitor)

    return target_product, _dedupe_competitors(related_competitors, excluded_asin=normalized_asin)


def _build_related_keyword(target_product: Competitor | None) -> str | None:
    if target_product is None:
        return None

    raw_title = re.sub(r"[^a-zA-Z0-9\s]", " ", target_product.title.lower())
    title_tokens = [
        token
        for token in raw_title.split()
        if len(token) > 2
        and token not in STOPWORDS
        and not re.search(r"\d", token)
    ]

    # 标题第一个词大概率是品牌，ASIN 竞品搜索里优先去掉品牌词，减少搜回同品牌自家变体。
    if len(title_tokens) >= 4:
        title_tokens = title_tokens[1:]

    query_tokens = title_tokens[:5]
    if not query_tokens:
        feature_tokens = []
        for feature in target_product.features:
            normalized_feature = re.sub(r"[^a-zA-Z0-9\s]", " ", feature.lower())
            feature_tokens.extend(
                token
                for token in normalized_feature.split()
                if len(token) > 2 and token not in STOPWORDS and not re.search(r"\d", token)
            )
        query_tokens = feature_tokens[:5]

    return " ".join(query_tokens) if query_tokens else None


async def _resolve_asin_competitors(asin: str, num_competitors: int) -> tuple[Competitor | None, list[Competitor]]:
    target_product = await scrape_single_product(asin)
    related_keyword = _build_related_keyword(target_product)
    fetch_limit = max(num_competitors * 3, 12)

    merged_candidates: list[Competitor] = []
    for query in [related_keyword, asin]:
        if not query:
            continue
        candidates = await scrape_amazon_competitors(keyword=query, num_competitors=fetch_limit)
        merged_candidates.extend(candidates)

        normalized_candidates = _dedupe_competitors(merged_candidates, excluded_asin=asin)
        if len(normalized_candidates) >= num_competitors:
            break

    if target_product is None:
        target_product, merged_candidates = _split_target_product(asin, merged_candidates)

    normalized_competitors = _dedupe_competitors(merged_candidates, excluded_asin=asin)[:num_competitors]
    return target_product, normalized_competitors


async def get_competitors_response(request: CompetitorRequest) -> CompetitorResponse:
    keyword = request.keyword.strip()
    num_competitors = request.num_competitors or 3
    input_mode = _detect_input_mode(keyword)

    logger.info("Fetching competitors for keyword='%s' count=%s mode=%s", keyword, num_competitors, input_mode)

    try:
        if input_mode == "asin":
            target_product, normalized_competitors = await _resolve_asin_competitors(keyword.upper(), num_competitors)
        else:
            competitors = await scrape_amazon_competitors(
                keyword=keyword,
                num_competitors=num_competitors,
            )
            target_product = None
            normalized_competitors = _dedupe_competitors(competitors)[:num_competitors]
    except ScraperConfigError as exc:
        raise AppError(
            status_code=500,
            code="SCRAPER_CONFIG_ERROR",
            message="抓取服务配置缺失，请检查后端环境变量",
            details={"reason": str(exc)},
        ) from exc
    except (ScraperRequestError, ScraperResponseError) as exc:
        raise AppError(
            status_code=502,
            code="SCRAPER_UPSTREAM_ERROR",
            message="竞品抓取服务暂时不可用，请稍后重试",
            details={"reason": str(exc)},
        ) from exc
    except Exception as exc:
        logger.exception("Unexpected error while fetching competitors")
        raise AppError(
            status_code=500,
            code="COMPETITOR_FETCH_FAILED",
            message="获取竞品数据失败，请稍后重试",
            details={"reason": str(exc)},
        ) from exc

    if input_mode == "asin" and target_product is None and not normalized_competitors:
        raise AppError(
            status_code=404,
            code="COMPETITORS_NOT_FOUND",
            message="未找到对应 ASIN 或同类竞品数据",
            details={"keyword": keyword},
        )

    if input_mode == "keyword" and not normalized_competitors:
        raise AppError(
            status_code=404,
            code="COMPETITORS_NOT_FOUND",
            message="未找到相关竞品数据",
            details={"keyword": keyword},
        )

    meta = persist_search_artifacts(
        keyword,
        len(normalized_competitors),
        normalized_competitors,
        input_mode=input_mode,
        target_product=target_product,
    )
    return CompetitorResponse(
        input_mode=input_mode,
        target_product=target_product,
        competitors=normalized_competitors,
        meta=meta,
    )
