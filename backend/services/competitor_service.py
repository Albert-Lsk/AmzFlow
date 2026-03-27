import logging
import re
from collections import Counter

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
    "for",
    "from",
    "in",
    "of",
    "on",
    "or",
    "the",
    "to",
    "with",
}
DESCRIPTOR_TOKENS = {
    "adjustable",
    "automatic",
    "basics",
    "bpa",
    "disposable",
    "electric",
    "ergonomic",
    "flexible",
    "foldable",
    "food",
    "grade",
    "great",
    "height",
    "high",
    "home",
    "insulated",
    "lightweight",
    "office",
    "portable",
    "premium",
    "professional",
    "rechargeable",
    "resistant",
    "sports",
    "stainless",
    "steel",
    "sturdy",
    "travel",
}
PRODUCT_HEAD_TOKENS = {
    "adapter",
    "bag",
    "basket",
    "bottle",
    "brush",
    "cable",
    "case",
    "chair",
    "charger",
    "compressor",
    "container",
    "cover",
    "desk",
    "dispenser",
    "fryer",
    "holder",
    "humidifier",
    "jar",
    "keyboard",
    "lamp",
    "light",
    "liner",
    "mat",
    "mug",
    "mouse",
    "organizer",
    "pan",
    "pillow",
    "pot",
    "pump",
    "rack",
    "riser",
    "shelf",
    "stand",
    "table",
    "tumbler",
    "vacuum",
}
CATEGORY_MODIFIER_TOKENS = {
    "air",
    "board",
    "book",
    "car",
    "coffee",
    "computer",
    "cooking",
    "cooling",
    "cup",
    "desk",
    "floor",
    "fryer",
    "kitchen",
    "laptop",
    "monitor",
    "notebook",
    "paper",
    "paddle",
    "phone",
    "printer",
    "sports",
    "straw",
    "study",
    "sup",
    "table",
    "travel",
    "water",
}


def _detect_input_mode(keyword: str) -> str:
    return "asin" if ASIN_PATTERN.fullmatch(keyword.strip().upper()) else "keyword"


def _extract_asin(product_url: str) -> str | None:
    match = re.search(r"/dp/([A-Z0-9]{10})", str(product_url), flags=re.IGNORECASE)
    return match.group(1).upper() if match else None


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]", " ", str(text).lower())).strip()


def _tokenize(text: str) -> list[str]:
    return [
        token
        for token in _normalize_text(text).split()
        if len(token) > 2 and token not in STOPWORDS and not token.isdigit()
    ]


def _parse_float(value: str | float | int) -> float | None:
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def _dedupe_competitors(competitors: list[Competitor], excluded_asin: str | None = None) -> list[Competitor]:
    deduped: list[Competitor] = []
    seen_keys: set[str] = set()

    for competitor in competitors:
        asin = _extract_asin(competitor.product_url)
        key = asin or competitor.title.strip().lower()
        if excluded_asin and asin == excluded_asin:
            continue
        if key in seen_keys:
            continue
        seen_keys.add(key)
        deduped.append(competitor)

    return deduped


def _extract_brand(title: str) -> str | None:
    tokens = _tokenize(title)
    return tokens[0] if tokens else None


def _extract_category_phrases(tokens: list[str], brand: str | None) -> list[str]:
    phrases: list[str] = []
    for index, token in enumerate(tokens):
        if token not in PRODUCT_HEAD_TOKENS:
            continue

        previous_candidates: list[str] = []
        back_index = index - 1
        while back_index >= 0 and len(previous_candidates) < 3:
            previous = tokens[back_index]
            if previous == brand or previous in DESCRIPTOR_TOKENS:
                back_index -= 1
                continue
            previous_candidates.insert(0, previous)
            back_index -= 1

        preferred_modifiers = [item for item in previous_candidates if item in CATEGORY_MODIFIER_TOKENS]
        if preferred_modifiers:
            selected_modifiers = preferred_modifiers[-2:]
        elif previous_candidates:
            selected_modifiers = previous_candidates[-1:]
        else:
            selected_modifiers = []

        phrase_tokens = [*selected_modifiers, token]
        phrase = " ".join(phrase_tokens).strip()
        if len(phrase.split()) >= 2:
            phrases.append(phrase)

    ordered: list[str] = []
    seen: set[str] = set()
    for phrase in phrases:
        if phrase in seen:
            continue
        seen.add(phrase)
        ordered.append(phrase)
    return ordered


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


def _build_related_queries(target_product: Competitor | None, asin: str) -> list[str]:
    if target_product is None:
        return [asin]

    title_tokens = _tokenize(target_product.title)
    feature_tokens = [token for feature in target_product.features for token in _tokenize(feature)]
    brand = _extract_brand(target_product.title)
    core_title_tokens = [token for token in title_tokens if token != brand] or title_tokens
    category_phrases = _extract_category_phrases(core_title_tokens, brand)
    feature_priority = [
        token for token, _ in Counter(feature_tokens).most_common() if token not in core_title_tokens
    ]
    filtered_title_tokens = [token for token in core_title_tokens if token not in DESCRIPTOR_TOKENS]
    category_tokens = category_phrases[0].split() if category_phrases else filtered_title_tokens[:2]

    query_candidates = [
        category_phrases[0] if category_phrases else "",
        " ".join((category_tokens + feature_priority[:2])[:4]),
        " ".join((filtered_title_tokens[:3] + feature_priority[:1])[:4]),
        " ".join(filtered_title_tokens[:4]),
        category_phrases[1] if len(category_phrases) > 1 else "",
        asin,
    ]

    ordered_queries: list[str] = []
    seen: set[str] = set()
    for query in query_candidates:
        cleaned = query.strip()
        if len(cleaned.split()) < 2 and cleaned != asin:
            continue
        if cleaned in seen:
            continue
        seen.add(cleaned)
        ordered_queries.append(cleaned)
    return ordered_queries or [asin]


def _score_competitor(candidate: Competitor, target_product: Competitor) -> float:
    target_brand = _extract_brand(target_product.title)
    candidate_brand = _extract_brand(candidate.title)
    ordered_target_title_tokens = [token for token in _tokenize(target_product.title) if token != target_brand]
    target_title_tokens = set(ordered_target_title_tokens)
    target_feature_tokens = set(token for feature in target_product.features for token in _tokenize(feature))
    candidate_title_tokens = set(token for token in _tokenize(candidate.title) if token != candidate_brand)
    candidate_feature_tokens = set(token for feature in candidate.features for token in _tokenize(feature))
    anchor_tokens = ordered_target_title_tokens[:3]

    title_overlap = len(candidate_title_tokens & target_title_tokens)
    feature_overlap = len(candidate_feature_tokens & target_feature_tokens)
    anchor_hits = sum(1 for token in anchor_tokens if token in candidate_title_tokens)

    score = (title_overlap * 3.0) + (feature_overlap * 1.8) + (anchor_hits * 2.2)

    target_price = _parse_float(target_product.price)
    candidate_price = _parse_float(candidate.price)
    if target_price and candidate_price:
        delta_ratio = abs(candidate_price - target_price) / max(target_price, 1)
        score += max(0.0, 1.6 - min(delta_ratio, 1.6))

    title_union = len(candidate_title_tokens | target_title_tokens)
    title_similarity = (len(candidate_title_tokens & target_title_tokens) / title_union) if title_union else 0.0
    if target_brand and candidate_brand and target_brand == candidate_brand:
        score -= 8.0
        if title_similarity >= 0.65:
            score -= 10.0

    if title_overlap == 0 and feature_overlap == 0:
        score -= 2.0

    return score


def _select_diverse_competitors(
    ranked_candidates: list[Competitor],
    limit: int,
    target_brand: str | None = None,
) -> list[Competitor]:
    selected: list[Competitor] = []
    selected_keys: set[str] = set()
    seen_brands: set[str] = set()

    def try_pick(allow_target_brand: bool, enforce_unique_brand: bool) -> bool:
        for competitor in ranked_candidates:
            brand = _extract_brand(competitor.title) or ""
            competitor_key = _extract_asin(competitor.product_url) or competitor.title.strip().lower()
            if competitor_key in selected_keys:
                continue
            if not allow_target_brand and target_brand and brand == target_brand:
                continue
            if enforce_unique_brand and brand and brand in seen_brands:
                continue
            selected.append(competitor)
            selected_keys.add(competitor_key)
            if brand:
                seen_brands.add(brand)
            return True
        return False

    while len(selected) < limit and try_pick(allow_target_brand=False, enforce_unique_brand=True):
        pass
    while len(selected) < limit and try_pick(allow_target_brand=False, enforce_unique_brand=False):
        pass
    while len(selected) < limit and try_pick(allow_target_brand=True, enforce_unique_brand=True):
        pass
    while len(selected) < limit and try_pick(allow_target_brand=True, enforce_unique_brand=False):
        pass

    return selected


async def _resolve_asin_competitors(asin: str, num_competitors: int) -> tuple[Competitor | None, list[Competitor]]:
    target_product = await scrape_single_product(asin)
    queries = _build_related_queries(target_product, asin)
    fetch_limit = max(num_competitors * 4, 16)
    merged_candidates: list[Competitor] = []
    last_error: Exception | None = None

    for query in queries:
        try:
            candidates = await scrape_amazon_competitors(keyword=query, num_competitors=fetch_limit)
        except (ScraperRequestError, ScraperResponseError) as exc:
            last_error = exc
            logger.warning("ASIN recall query failed for asin=%s query='%s': %s", asin, query, exc)
            continue
        merged_candidates.extend(candidates)

    if not merged_candidates and last_error is not None:
        raise last_error

    if target_product is None:
        target_product, merged_candidates = _split_target_product(asin, merged_candidates)

    normalized_candidates = _dedupe_competitors(merged_candidates, excluded_asin=asin)
    if target_product is None:
        return None, normalized_candidates[:num_competitors]

    ranked_candidates = sorted(
        normalized_candidates,
        key=lambda competitor: _score_competitor(competitor, target_product),
        reverse=True,
    )
    return target_product, _select_diverse_competitors(ranked_candidates, num_competitors, target_brand=_extract_brand(target_product.title))


async def get_competitors_response(request: CompetitorRequest) -> CompetitorResponse:
    keyword = request.keyword.strip()
    num_competitors = request.num_competitors or 3
    input_mode = _detect_input_mode(keyword)

    logger.info("Fetching competitors for keyword='%s' count=%s mode=%s", keyword, num_competitors, input_mode)

    try:
        if input_mode == "asin":
            target_product, normalized_competitors = await _resolve_asin_competitors(keyword.upper(), num_competitors)
        else:
            competitors = await scrape_amazon_competitors(keyword=keyword, num_competitors=num_competitors)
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
