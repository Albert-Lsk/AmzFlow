import re
from collections import Counter
from pathlib import Path

from exceptions import AppError
from models import Competitor, CopyBullet, CopyContent, CopyRequest, CopyResponse
from storage import load_search_artifact, persist_copy_artifact

STYLE_PROFILES = {
    "balanced": {
        "label": "平衡转化",
        "title_suffix": "把核心体验和购买理由说清楚",
        "hook_focus": "先给结果，再解释为什么值得买",
        "bullet_emphasis": ["核心收益", "体验细节", "场景适配", "信任证明", "下单推动"],
    },
    "conversion": {
        "label": "转化优先",
        "title_suffix": "突出立刻可感知的收益和下单理由",
        "hook_focus": "优先消除犹豫，强调买后立刻得到什么",
        "bullet_emphasis": ["痛点击穿", "直接收益", "风险降低", "社证背书", "行动引导"],
    },
    "feature": {
        "label": "功能拆解",
        "title_suffix": "把功能点和适用场景拆开说明",
        "hook_focus": "按功能结构化展开，让用户迅速理解配置价值",
        "bullet_emphasis": ["功能亮点", "规格能力", "使用方式", "兼容场景", "比较优势"],
    },
    "premium": {
        "label": "高客单溢价",
        "title_suffix": "突出品质感、场景感和信任收口",
        "hook_focus": "从质感和体验升级切入，避免廉价促销语气",
        "bullet_emphasis": ["品质质感", "体验升级", "细节设计", "礼品/家居场景", "信任与价值"],
    },
}


def _clean_feature(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text or "").strip(" -•\t\r\n")
    return cleaned


def _display_keyword(keyword: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\s\-_/]*", keyword):
        return " ".join(part.capitalize() for part in keyword.split())
    return keyword


def _pick_top_features(competitors: list[Competitor], limit: int = 4) -> list[str]:
    features: list[str] = []
    for competitor in competitors:
        for feature in competitor.features:
            cleaned = _clean_feature(feature)
            if cleaned:
                features.append(cleaned)

    ordered_unique: list[str] = []
    seen: set[str] = set()
    counts = Counter(feature.lower() for feature in features)

    for feature in sorted(features, key=lambda item: (-counts[item.lower()], len(item))):
        lowered = feature.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        ordered_unique.append(feature)
        if len(ordered_unique) == limit:
            break

    return ordered_unique


def _parse_float(value: str) -> float | None:
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def _parse_int(value: str) -> int | None:
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else None


def _extract_asin(product_url: str) -> str | None:
    match = re.search(r"/dp/([A-Z0-9]{10})", str(product_url), flags=re.IGNORECASE)
    return match.group(1) if match else None


def _detect_input_mode(keyword: str, competitors: list[Competitor]) -> str:
    normalized_keyword = keyword.strip().upper()
    if re.fullmatch(r"[A-Z0-9]{10}", normalized_keyword):
        for competitor in competitors:
            asin = _extract_asin(competitor.product_url)
            if asin == normalized_keyword:
                return "asin_single_product"
        return "asin_like"
    if len(competitors) == 1:
        return "single_product"
    return "keyword_cluster"


def _build_proof_points(competitors: list[Competitor]) -> list[str]:
    ratings = [value for item in competitors if (value := _parse_float(item.rating)) is not None]
    review_counts = [value for item in competitors if (value := _parse_int(item.review_count)) is not None]
    prices = [value for item in competitors if (value := _parse_float(item.price)) is not None]

    proof_points: list[str] = []
    if ratings:
        proof_points.append(f"竞品最高评分约 {max(ratings):.1f} 分，可作为信任背书。")
    if review_counts:
        proof_points.append(f"竞品最高评论量约 {max(review_counts):,} 条，说明用户关注度足够高。")
    if prices:
        proof_points.append(f"当前价格带大致落在 ${min(prices):.2f} - ${max(prices):.2f}，适合做价格锚点。")

    return proof_points or ["优先强调真实使用价值和清晰场景，先建立信任再推动转化。"]


def _build_search_term_seeds(keyword: str, features: list[str], competitors: list[Competitor]) -> list[str]:
    seeds = [keyword.strip()]
    seeds.extend(features[:4])
    seeds.extend(item.title for item in competitors[:2])

    ordered: list[str] = []
    seen: set[str] = set()
    for item in seeds:
        cleaned = _clean_feature(item)
        if not cleaned:
            continue
        lowered = cleaned.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        ordered.append(cleaned)
    return ordered[:8]


def _build_title_options(keyword: str, features: list[str], style: str, input_mode: str) -> list[str]:
    profile = STYLE_PROFILES[style]
    display_keyword = _display_keyword(keyword)
    primary = features[0] if features else f"{display_keyword} 核心体验"
    secondary = features[1] if len(features) > 1 else "更省心的日常使用感"
    tertiary = features[2] if len(features) > 2 else "更明确的使用场景"

    if input_mode.startswith("asin"):
        return [
            f"{display_keyword}：围绕 {primary} 放大单品优势，{profile['title_suffix']}",
            f"{display_keyword} Listing 重写：主打 {primary} + {secondary}，避免写成泛品类描述",
            f"{display_keyword} Amazon 标题方案：先讲 {primary}，再补 {tertiary}",
        ]

    return [
        f"{display_keyword}：主打 {primary}，并把 {secondary} 说透",
        f"{display_keyword}：围绕 {primary} + {tertiary} 组织转化型标题",
        f"{display_keyword}：用 {primary} 打头阵，再用 {secondary} 完成收口",
    ]


def _build_positioning(keyword: str, style: str, input_mode: str, features: list[str]) -> str:
    profile = STYLE_PROFILES[style]
    primary = features[0] if features else f"{keyword} 的核心使用体验"
    if input_mode.startswith("asin"):
        return f"当前更适合按单品拆解方式写文案，围绕 {primary} 做放大，不要写成整个品类的泛泛介绍。"
    return f"当前更适合按品类竞争方式写文案，先用 {primary} 拉开差异，再用 {profile['hook_focus']} 完成转化。"


def _build_differentiation_notes(input_mode: str, keyword: str, features: list[str], competitors: list[Competitor]) -> list[str]:
    primary = features[0] if features else f"{keyword} 核心体验"
    secondary = features[1] if len(features) > 1 else "使用便捷性"
    if input_mode.startswith("asin"):
        return [
            f"这是偏单品分析模式，标题和 Bullet 应围绕同一款产品的 {primary} 展开。",
            f"不要写成类目报告，重点是把这款商品为什么比普通 {keyword} 更值得买讲清楚。",
            f"把 {secondary} 放进第二或第三条 Bullet，形成主卖点后的补强。",
        ]
    return [
        f"这是偏类目竞争模式，先提炼 {primary} 作为主卖点，再补 {secondary} 做差异放大。",
        f"文案里要暗示“为什么选这款而不是常见竞品”，但不要直接点名竞品。",
        "Bullet 顺序建议从收益、场景、细节、信任、行动依次展开。",
    ]


def _build_bullets(
    keyword: str,
    features: list[str],
    proof_points: list[str],
    style: str,
    input_mode: str,
) -> list[CopyBullet]:
    profile = STYLE_PROFILES[style]
    feature_pool = features + [
        f"{keyword} 的高频使用场景",
        "更省心的日常操作体验",
        "能直接感知到的细节差异",
    ]

    heading_presets = profile["bullet_emphasis"]
    body_templates = [
        f"围绕 {feature_pool[0]} 开头，先告诉用户买回去第一时间能感受到什么价值。",
        f"把 {feature_pool[1]} 写成具体体验，不要只写空泛形容词，要让用户脑补出使用画面。",
        f"补充 {feature_pool[2]} 和使用场景，让用户知道这款 {keyword} 不是纸面参数好看，而是真的更顺手。",
        proof_points[0],
        "最后一条用购买理由或行动引导收口，推动用户继续浏览、收藏或下单。",
    ]

    if input_mode.startswith("asin"):
        body_templates[0] = f"单品模式下第一条直接放 {feature_pool[0]}，让用户知道这款具体商品最强的地方是什么。"
        body_templates[2] = f"第三条强调这款商品在 {feature_pool[2]} 上的具体差异，避免写成泛品类话术。"

    return [
        CopyBullet(heading=heading_presets[index], body=body_templates[index])
        for index in range(5)
    ]


def _build_description(keyword: str, features: list[str], style: str, input_mode: str, proof_points: list[str]) -> str:
    primary = features[0] if features else f"{keyword} 的核心体验"
    secondary = features[1] if len(features) > 1 else "细节使用感"
    profile = STYLE_PROFILES[style]
    if input_mode.startswith("asin"):
        return (
            f"这版文案建议把 {keyword} 当成单品来写，先用 {primary} 打头，再把 {secondary} 和真实使用场景写进去。"
            f"整体语气保持 {profile['label']} 风格，结尾再用 {proof_points[0]} 做信任收口。"
        )
    return (
        f"这版文案建议把 {keyword} 按类目竞争方式呈现：先强调 {primary}，再补足 {secondary}，"
        f"中段穿插场景和细节，最后用 {proof_points[0]} 形成信任闭环。"
    )


def generate_copy_response(request: CopyRequest, base_dir: Path | None = None) -> CopyResponse:
    try:
        artifact, listings_file = load_search_artifact(request.record_id, base_dir=base_dir)
    except FileNotFoundError as exc:
        raise AppError(
            status_code=404,
            code="SEARCH_RECORD_NOT_FOUND",
            message="未找到对应的搜索记录，请先完成竞品搜索",
            details={"record_id": request.record_id},
        ) from exc

    keyword = artifact["keyword"]
    target_product_payload = artifact.get("target_product")
    target_product = Competitor(**target_product_payload) if target_product_payload else None
    competitors = [Competitor(**item) for item in artifact["competitors"]]
    source_products = [target_product, *competitors] if target_product else competitors

    if not source_products:
        raise AppError(
            status_code=404,
            code="COPY_SOURCE_EMPTY",
            message="搜索记录中没有可用竞品数据，无法生成文案",
            details={"record_id": request.record_id},
        )

    style = request.style
    feature_source = [target_product] if target_product else competitors
    top_features = _pick_top_features(feature_source or competitors)
    input_mode = artifact.get("input_mode") or _detect_input_mode(keyword, source_products)
    proof_points = _build_proof_points(source_products)
    profile = STYLE_PROFILES[style]
    display_keyword = _display_keyword(keyword)
    title_options = _build_title_options(keyword, top_features, style, input_mode)

    copy = CopyContent(
        style=style,
        style_label=profile["label"],
        input_mode=input_mode,
        amazon_title=title_options[0],
        title_options=title_options,
        hero_hook=f"{profile['hook_focus']}。首屏主打 {top_features[0] if top_features else f'{display_keyword} 核心体验'}，后面再补场景和信任理由。",
        target_audience=(
            f"适合正在挑选 {display_keyword}，并且更在意 {top_features[0] if top_features else '核心体验'}"
            " 与购买确定感的用户。"
        ),
        positioning=_build_positioning(display_keyword, style, input_mode, top_features),
        key_angles=[
            f"第一角度主打 {top_features[0] if top_features else f'{display_keyword} 核心体验'}，让用户立刻理解这款产品的核心价值。",
            f"第二角度补充 {top_features[1] if len(top_features) > 1 else '细节使用体验'}，把体验差异写具体。",
            f"第三角度结合 {profile['label']} 风格，用证明、场景和行动语句完成转化闭环。",
        ],
        bullets=_build_bullets(display_keyword, top_features, proof_points, style, input_mode),
        description_paragraph=_build_description(display_keyword, top_features, style, input_mode, proof_points),
        search_term_seeds=_build_search_term_seeds(display_keyword, top_features, source_products),
        differentiation_notes=_build_differentiation_notes(input_mode, display_keyword, top_features, source_products),
        proof_points=proof_points,
        cta=f"先用标题和前两条 Bullet 把 {display_keyword} 的核心购买理由打透，再引导用户继续看详情并形成下单动作。",
    )

    meta = persist_copy_artifact(
        record_id=request.record_id,
        keyword=keyword,
        source_listings_file=listings_file,
        copy=copy,
        style=style,
        input_mode=input_mode,
        base_dir=base_dir,
    )
    return CopyResponse(copy_content=copy, meta=meta)
