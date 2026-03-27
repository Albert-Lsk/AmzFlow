import re
from collections import Counter
from pathlib import Path

from exceptions import AppError
from models import Competitor, CopyBullet, CopyContent, CopyRequest, CopyResponse
from storage import load_search_artifact, persist_copy_artifact

STYLE_PROFILES = {
    "balanced": {
        "label": "平衡转化",
        "hook_focus": "先把购买理由说透，再把细节和信任点补齐",
        "bullet_heads": ["先讲核心收益", "再把体验写具体", "细节差异补到位", "信任理由别缺席", "最后推动下单"],
    },
    "conversion": {
        "label": "转化优先",
        "hook_focus": "优先压住犹豫，让用户先看到结果和风险降低",
        "bullet_heads": ["先压住犹豫", "结果要立刻可感知", "把顾虑提前拆掉", "再补一脚信任", "直接给出下单理由"],
    },
    "feature": {
        "label": "功能拆解",
        "hook_focus": "按功能块和场景块拆开写，让信息密度更高",
        "bullet_heads": ["功能块一", "功能块二", "场景块", "细节块", "转化收口"],
    },
    "premium": {
        "label": "高客单溢价",
        "hook_focus": "先写质感和体验升级，再把价值感稳稳收住",
        "bullet_heads": ["质感先立住", "体验再拔高", "细节要有画面", "场景要有档次", "价值感收口"],
    },
}

MATERIAL_KEYWORDS = {
    "stainless": "不锈钢材质",
    "steel": "金属结构",
    "aluminum": "铝合金材质",
    "silicone": "硅胶触感",
    "cotton": "棉质面料",
    "bamboo": "竹木质感",
    "wood": "木质细节",
    "leather": "皮质触感",
    "glass": "玻璃质感",
    "fabric": "布艺细节",
}

SCENE_KEYWORDS = {
    "office": "办公场景",
    "desk": "桌面使用场景",
    "home": "家庭场景",
    "travel": "出行场景",
    "camp": "露营场景",
    "kitchen": "厨房场景",
    "bedroom": "卧室场景",
    "gift": "送礼场景",
    "car": "车载场景",
    "outdoor": "户外场景",
}

SOLUTION_KEYWORDS = {
    "anti-slip": "更稳不打滑",
    "non-slip": "更稳不打滑",
    "leak": "减少漏液/渗漏顾虑",
    "fold": "收纳更省事",
    "foldable": "收纳更省事",
    "recharge": "摆脱线材束缚",
    "auto-off": "自动停机更省心",
    "waterproof": "更抗造耐用",
    "portable": "拿取和移动更轻松",
    "adjustable": "使用姿势更灵活",
    "quiet": "运行更安静",
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip(" -•\t\r\n")


def _display_keyword(keyword: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9\s\-_/]*", keyword):
        return " ".join(part.capitalize() for part in keyword.split())
    return keyword


def _short_title(title: str, limit: int = 48) -> str:
    cleaned = _clean_text(title)
    if not cleaned:
        return "这款产品"
    return cleaned if len(cleaned) <= limit else f"{cleaned[:limit].rstrip()}..."


def _parse_float(value: str) -> float | None:
    match = re.search(r"\d+(?:\.\d+)?", str(value))
    return float(match.group()) if match else None


def _parse_int(value: str) -> int | None:
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else None


def _dedupe_texts(items: list[str], limit: int | None = None) -> list[str]:
    ordered: list[str] = []
    seen: set[str] = set()
    for item in items:
        cleaned = _clean_text(item)
        if not cleaned:
            continue
        lowered = cleaned.lower()
        if lowered in seen:
            continue
        seen.add(lowered)
        ordered.append(cleaned)
        if limit and len(ordered) >= limit:
            break
    return ordered


def _collect_feature_candidates(products: list[Competitor]) -> list[str]:
    all_features: list[str] = []
    for product in products:
        all_features.extend(product.features)

    cleaned_features = [_clean_text(feature) for feature in all_features if _clean_text(feature)]
    counts = Counter(feature.lower() for feature in cleaned_features)
    ordered = sorted(cleaned_features, key=lambda item: (-counts[item.lower()], len(item)))
    return _dedupe_texts(ordered)


def _collect_grouped_angles(features: list[str], keyword: str) -> dict[str, str]:
    display_keyword = _display_keyword(keyword)
    material = next(
        (
            MATERIAL_KEYWORDS[key]
            for feature in features
            for key in MATERIAL_KEYWORDS
            if key in feature.lower()
        ),
        "做工和耐用细节",
    )
    scenario = next(
        (
            SCENE_KEYWORDS[key]
            for feature in features
            for key in SCENE_KEYWORDS
            if key in feature.lower()
        ),
        f"{display_keyword} 的高频使用场景",
    )
    solution = next(
        (
            SOLUTION_KEYWORDS[key]
            for feature in features
            for key in SOLUTION_KEYWORDS
            if key in feature.lower()
        ),
        "减少常见顾虑和使用阻力",
    )

    return {
        "primary": features[0] if features else f"{display_keyword} 的核心体验",
        "secondary": features[1] if len(features) > 1 else "更顺手的日常使用感",
        "differentiator": features[2] if len(features) > 2 else "不容易被普通竞品替代的细节",
        "material": material,
        "scenario": scenario,
        "solution": solution,
    }


def _build_target_advantages(target_product: Competitor | None, competitors: list[Competitor]) -> list[str]:
    if not target_product:
        return []

    competitor_features = {feature.lower() for item in competitors for feature in item.features}
    unique_features = [feature for feature in target_product.features if feature.lower() not in competitor_features]
    return _dedupe_texts(unique_features or target_product.features, limit=3)


def _build_proof_points(target_product: Competitor | None, competitors: list[Competitor]) -> list[str]:
    source_products = [target_product, *competitors] if target_product else competitors
    ratings = [value for item in source_products if item and (value := _parse_float(item.rating)) is not None]
    reviews = [value for item in source_products if item and (value := _parse_int(item.review_count)) is not None]
    prices = [value for item in source_products if item and (value := _parse_float(item.price)) is not None]

    proof_points: list[str] = []
    if target_product:
        target_rating = _parse_float(target_product.rating)
        competitor_ratings = [value for item in competitors if (value := _parse_float(item.rating)) is not None]
        if target_rating is not None and competitor_ratings:
            competitor_average = sum(competitor_ratings) / len(competitor_ratings)
            if target_rating >= competitor_average:
                proof_points.append(
                    f"目标单品评分约 {target_rating:.1f}，不低于当前竞品均值 {competitor_average:.1f}，适合放在信任段落。"
                )
            else:
                proof_points.append(
                    f"竞品均值评分约 {competitor_average:.1f}，文案里更要把核心体验和差异点讲具体，别只堆形容词。"
                )

    if ratings:
        proof_points.append(f"同类商品评分大多集中在 {min(ratings):.1f} - {max(ratings):.1f} 分，可拿来设置信任锚点。")
    if reviews:
        proof_points.append(f"头部竞品评论量最高约 {max(reviews):,} 条，说明用户会盯着真实体验和口碑看。")
    if prices:
        proof_points.append(f"当前价格带约在 ${min(prices):.2f} - ${max(prices):.2f}，标题和 Bullet 要对得起这个价位预期。")

    return _dedupe_texts(proof_points, limit=4) or ["先把可感知收益和真实使用场景说清楚，再让用户自己完成信任判断。"]


def _build_search_term_seeds(
    keyword: str,
    grouped_angles: dict[str, str],
    target_advantages: list[str],
    source_products: list[Competitor],
) -> list[str]:
    seeds = [
        keyword,
        grouped_angles["primary"],
        grouped_angles["secondary"],
        grouped_angles["differentiator"],
        grouped_angles["material"],
        grouped_angles["scenario"],
        *target_advantages,
        *[product.title for product in source_products[:2]],
    ]
    return _dedupe_texts(seeds, limit=8)


def _build_title_options(
    keyword: str,
    grouped_angles: dict[str, str],
    style: str,
    input_mode: str,
    target_product: Competitor | None,
) -> list[str]:
    profile = STYLE_PROFILES[style]
    display_keyword = _display_keyword(keyword)
    product_label = _short_title(target_product.title) if target_product else display_keyword
    primary = grouped_angles["primary"]
    secondary = grouped_angles["secondary"]
    differentiator = grouped_angles["differentiator"]
    scenario = grouped_angles["scenario"]
    material = grouped_angles["material"]

    if input_mode == "asin_focus":
        style_titles = {
            "balanced": [
                f"{product_label}｜主打 {primary}，再把 {secondary} 和 {scenario} 讲清楚",
                f"{product_label}｜围绕 {primary} 写单品优势，别写成泛品类废话",
                f"{product_label}｜先讲 {primary}，再补 {differentiator}，把购买理由说完整",
                f"{product_label}｜用 {primary} 打头阵，把这款单品为什么更值讲透",
            ],
            "conversion": [
                f"{product_label}｜先讲 {primary}，立刻压住用户犹豫",
                f"{product_label}｜用 {primary} + {secondary} 直给下单理由",
                f"{product_label}｜围绕 {differentiator} 做差异化，不让它淹没在同类里",
                f"{product_label}｜把 {scenario} 的结果写在前面，让用户一眼看到价值",
            ],
            "feature": [
                f"{product_label}｜{primary} + {secondary} + {differentiator} 的结构化单品标题",
                f"{product_label}｜先列 {primary}，再补 {scenario} 和 {material}",
                f"{product_label}｜功能点先写清，再把单品差异补完整",
                f"{product_label}｜用 {primary} 打头，把配置价值拆开讲",
            ],
            "premium": [
                f"{product_label}｜围绕 {material} 与 {primary}，写出更有质感的升级体验",
                f"{product_label}｜先立住 {primary}，再用 {scenario} 拉出更高价值感",
                f"{product_label}｜把 {material}、{secondary} 和使用体验收进一个高客单标题里",
                f"{product_label}｜别贱卖感受，用 {differentiator} 把溢价理由立起来",
            ],
        }
        return style_titles[style]

    style_titles = {
        "balanced": [
            f"{display_keyword}｜主打 {primary}，把 {secondary} 和 {scenario} 一次讲清",
            f"{display_keyword}｜先把 {primary} 讲透，再用 {differentiator} 拉开差异",
            f"{display_keyword}｜围绕 {primary} + {secondary} 做更像 Amazon Listing 的标题",
            f"{display_keyword}｜让 {primary} 打头阵，再用 {material} 和场景补完整",
        ],
        "conversion": [
            f"{display_keyword}｜先讲 {primary}，再用 {secondary} 压住购买犹豫",
            f"{display_keyword}｜把 {scenario} 的结果写前面，用户更容易秒懂价值",
            f"{display_keyword}｜围绕 {differentiator} 和 {primary} 组织转化型标题",
            f"{display_keyword}｜先给下单理由，再补 {material} 和细节，不拖泥带水",
        ],
        "feature": [
            f"{display_keyword}｜{primary} + {secondary} + {differentiator} 的功能拆解标题",
            f"{display_keyword}｜先写 {primary}，再补 {scenario} 与 {material}",
            f"{display_keyword}｜把配置点和使用场景拆开写，信息密度更高",
            f"{display_keyword}｜围绕 {primary} 组织结构化标题，让用户一眼读懂",
        ],
        "premium": [
            f"{display_keyword}｜围绕 {material} 与 {primary}，写出更高级的体验感",
            f"{display_keyword}｜先写 {primary} 的升级感，再补 {scenario} 的画面感",
            f"{display_keyword}｜把 {secondary} 和细节感受收进一个更像高客单的标题里",
            f"{display_keyword}｜少点促销腔，多用 {differentiator} 讲价值感",
        ],
    }
    return style_titles[style]


def _build_target_audience(keyword: str, grouped_angles: dict[str, str], input_mode: str) -> str:
    display_keyword = _display_keyword(keyword)
    if input_mode == "asin_focus":
        return f"适合已经在看这款 {display_keyword} 或同类替代品、会认真比较 {grouped_angles['primary']} 和 {grouped_angles['secondary']} 的用户。"
    return f"适合正在挑选 {display_keyword}，更在意 {grouped_angles['primary']}、{grouped_angles['scenario']} 和真实使用差异的用户。"


def _build_positioning(grouped_angles: dict[str, str], style: str, input_mode: str) -> str:
    profile = STYLE_PROFILES[style]
    if input_mode == "asin_focus":
        return (
            f"当前是单品分析模式，整版文案应围绕同一款商品的 {grouped_angles['primary']} 展开，"
            f"第二层补 {grouped_angles['secondary']}，第三层再用 {grouped_angles['differentiator']} 把差异坐实。"
        )
    return (
        f"当前是类目竞争模式，先用 {grouped_angles['primary']} 抢主卖点，再把 {grouped_angles['secondary']} 和 {grouped_angles['scenario']} 铺开。"
        f" 整体语气按“{profile['label']}”收束，避免空泛赞美。"
    )


def _build_key_angles(
    grouped_angles: dict[str, str],
    proof_points: list[str],
    style: str,
    input_mode: str,
    target_advantages: list[str],
) -> list[str]:
    profile = STYLE_PROFILES[style]
    angles = [
        f"主角度先打 {grouped_angles['primary']}，这是用户最该一眼读懂的购买理由。",
        f"第二角度用 {grouped_angles['secondary']} 把体验写具体，别只堆抽象形容词。",
        f"第三角度把 {grouped_angles['scenario']} 拉进来，让用户能脑补出真实使用画面。",
        f"第四角度拿 {proof_points[0]} 做信任收口，让整版文案不悬空。",
    ]
    if input_mode == "asin_focus" and target_advantages:
        angles[1] = f"第二角度直接放单品独有的 {target_advantages[0]}，别把目标商品写成普通类目款。"
    angles.append(f"全篇保持“{profile['label']}”语气，少废话，多结果感。")
    return angles


def _build_differentiation_notes(
    keyword: str,
    grouped_angles: dict[str, str],
    input_mode: str,
    target_advantages: list[str],
) -> list[str]:
    display_keyword = _display_keyword(keyword)
    if input_mode == "asin_focus":
        emphasis = target_advantages[0] if target_advantages else grouped_angles["primary"]
        secondary = target_advantages[1] if len(target_advantages) > 1 else grouped_angles["secondary"]
        return [
            f"这是单品模式，标题和前两条 Bullet 都要围绕 {emphasis} 打，不要回到泛泛的 {display_keyword} 品类介绍。",
            f"第二层差异建议补 {secondary}，把“这款具体商品为什么更值”写清楚。",
            f"同类竞品只用来反衬，不要点名对比，重点是把目标单品卖相立住。",
        ]
    return [
        f"这是类目模式，先用 {grouped_angles['primary']} 抢第一卖点，再让 {grouped_angles['secondary']} 做补强。",
        f"文案里要暗示“为什么不是普通 {display_keyword}”，但别直接点名竞品。",
        f"Bullet 排序建议按收益、场景、细节、信任、行动推进，别东一榔头西一棒槌。",
    ]


def _build_bullets(
    keyword: str,
    grouped_angles: dict[str, str],
    proof_points: list[str],
    style: str,
    input_mode: str,
    target_advantages: list[str],
) -> list[CopyBullet]:
    display_keyword = _display_keyword(keyword)
    profile = STYLE_PROFILES[style]
    heads = profile["bullet_heads"]
    primary = target_advantages[0] if input_mode == "asin_focus" and target_advantages else grouped_angles["primary"]
    secondary = target_advantages[1] if input_mode == "asin_focus" and len(target_advantages) > 1 else grouped_angles["secondary"]

    bullets = [
        CopyBullet(
            heading=heads[0],
            body=f"第一条直接写 {primary} 带来的结果感，让用户一进详情页就知道这款 {display_keyword} 最值得买的点是什么。",
            proof_hint=proof_points[0],
            scenario="标题下方首屏位置",
        ),
        CopyBullet(
            heading=heads[1],
            body=f"第二条把 {secondary} 拆成看得见、用得到的体验，不准只写“高品质”“更高级”这种空话。",
            proof_hint="优先写能被用户立刻感知到的操作感、手感或效率提升。",
            scenario=grouped_angles["scenario"],
        ),
        CopyBullet(
            heading=heads[2],
            body=f"第三条把 {grouped_angles['differentiator']} 和 {grouped_angles['solution']} 放一起，告诉用户这款产品具体替他省了什么心。",
            proof_hint="这里适合补参数、结构细节或具体使用前后对比。",
            scenario="详情页中段，承接前两条卖点",
        ),
        CopyBullet(
            heading=heads[3],
            body=f"第四条别再抒情，直接塞进评分、评论量、价格带或做工信息，把信任理由钉死。",
            proof_hint=proof_points[1] if len(proof_points) > 1 else proof_points[0],
            scenario=f"与 {grouped_angles['material']} 或真实口碑放在同一段更顺手",
        ),
        CopyBullet(
            heading=heads[4],
            body=f"最后一条用购买理由收口：先复述 {primary}，再提醒 {grouped_angles['scenario']} 和整体体验，推动继续浏览或直接下单。",
            proof_hint="收口要短，别写成鸡汤。",
            scenario="详情页尾部或 A+ 前的最后一条 Bullet",
        ),
    ]

    if input_mode == "asin_focus":
        bullets[2].body = f"第三条要把这款单品的 {grouped_angles['differentiator']} 写成具体优势，别让它看起来只是普通 {display_keyword}。"
        bullets[4].body = f"最后一条回扣这款单品的 {primary} 和 {secondary}，形成“看完就知道为什么选它”的收口。"

    return bullets


def _build_description(
    keyword: str,
    grouped_angles: dict[str, str],
    proof_points: list[str],
    style: str,
    input_mode: str,
    target_advantages: list[str],
) -> str:
    display_keyword = _display_keyword(keyword)
    profile = STYLE_PROFILES[style]
    primary = target_advantages[0] if input_mode == "asin_focus" and target_advantages else grouped_angles["primary"]
    if input_mode == "asin_focus":
        return (
            f"这版 Listing 描述建议把重心压在单品本身：先用 {primary} 讲清这款 {display_keyword} 最值得买的地方，"
            f"再补 {grouped_angles['secondary']} 和 {grouped_angles['scenario']}，中段顺手塞进 {proof_points[0]}。"
            f"整体按“{profile['label']}”语气收束，别写成泛品类说明书。"
        )
    return (
        f"这版 Listing 描述建议按类目竞争思路展开：第一段先抢 {grouped_angles['primary']}，第二段补 {grouped_angles['secondary']} 和 {grouped_angles['scenario']}，"
        f"第三段再用 {grouped_angles['material']}、{grouped_angles['solution']} 和 {proof_points[0]} 把可信度补齐。"
        f" 这样整版信息结构更像 Amazon Listing，而不是一坨空话。"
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
    competitors = [Competitor(**item) for item in artifact.get("competitors", [])]
    source_products = [target_product, *competitors] if target_product else competitors

    if not source_products:
        raise AppError(
            status_code=404,
            code="COPY_SOURCE_EMPTY",
            message="搜索记录中没有可用竞品数据，无法生成文案",
            details={"record_id": request.record_id},
        )

    style = request.style
    input_mode = "asin_focus" if artifact.get("input_mode") == "asin" else "keyword_cluster"
    ordered_features = _collect_feature_candidates(source_products)
    target_advantages = _build_target_advantages(target_product, competitors)
    grouped_angles = _collect_grouped_angles(target_advantages + ordered_features, keyword)
    proof_points = _build_proof_points(target_product, competitors)
    title_options = _build_title_options(keyword, grouped_angles, style, input_mode, target_product)
    profile = STYLE_PROFILES[style]
    display_keyword = _display_keyword(keyword)

    copy = CopyContent(
        style=style,
        style_label=profile["label"],
        input_mode=input_mode,
        amazon_title=title_options[0],
        title_options=title_options,
        hero_hook=(
            f"{profile['hook_focus']}。首屏先打 {grouped_angles['primary']}，再把 {grouped_angles['secondary']} 和 {grouped_angles['scenario']} 接上，"
            "让文案看起来像真在卖货，不是在做课堂总结。"
        ),
        target_audience=_build_target_audience(keyword, grouped_angles, input_mode),
        positioning=_build_positioning(grouped_angles, style, input_mode),
        key_angles=_build_key_angles(grouped_angles, proof_points, style, input_mode, target_advantages),
        bullets=_build_bullets(keyword, grouped_angles, proof_points, style, input_mode, target_advantages),
        description_paragraph=_build_description(keyword, grouped_angles, proof_points, style, input_mode, target_advantages),
        search_term_seeds=_build_search_term_seeds(keyword, grouped_angles, target_advantages, source_products),
        differentiation_notes=_build_differentiation_notes(keyword, grouped_angles, input_mode, target_advantages),
        proof_points=proof_points,
        cta=f"先用标题和前两条 Bullet 把 {display_keyword} 的购买理由打透，再把信任点补上，最后推动用户继续看详情或直接下单。",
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
