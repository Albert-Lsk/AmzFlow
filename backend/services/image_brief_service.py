import re
from pathlib import Path

from exceptions import AppError
from models import Competitor, ImageBriefCard, ImageBriefContent, ImageBriefRequest, ImageBriefResponse
from storage import load_copy_artifact, load_search_artifact, persist_image_brief_artifact


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text or "").strip(" -•\t\r\n")


def _dedupe(items: list[str], limit: int | None = None) -> list[str]:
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


def _pick_focus_points(products: list[Competitor]) -> list[str]:
    features: list[str] = []
    for product in products:
        features.extend(product.features)
    return _dedupe(features, limit=4)


def generate_image_brief_response(request: ImageBriefRequest, base_dir: Path | None = None) -> ImageBriefResponse:
    try:
        artifact, listings_file = load_search_artifact(request.record_id, base_dir=base_dir)
    except FileNotFoundError as exc:
        raise AppError(
            status_code=404,
            code="SEARCH_RECORD_NOT_FOUND",
            message="未找到对应的搜索记录，无法生成图片 brief",
            details={"record_id": request.record_id},
        ) from exc

    target_product_payload = artifact.get("target_product")
    target_product = Competitor(**target_product_payload) if target_product_payload else None
    competitors = [Competitor(**item) for item in artifact.get("competitors", [])]
    source_products = [target_product, *competitors] if target_product else competitors
    if not source_products:
        raise AppError(
            status_code=404,
            code="IMAGE_BRIEF_SOURCE_EMPTY",
            message="搜索记录中没有可用商品数据，无法生成图片 brief",
            details={"record_id": request.record_id},
        )

    copy_payload = None
    copy_file = None
    try:
        copy_payload, copy_file = load_copy_artifact(request.record_id, base_dir=base_dir)
    except FileNotFoundError:
        pass

    keyword = artifact["keyword"]
    focus_points = _pick_focus_points(source_products)
    primary_focus = focus_points[0] if focus_points else f"{keyword} 的核心卖点"
    secondary_focus = focus_points[1] if len(focus_points) > 1 else "真实使用场景"
    tertiary_focus = focus_points[2] if len(focus_points) > 2 else "结构和做工细节"
    headline_seed = (copy_payload or {}).get("copy", {}).get("amazon_title") or (target_product.title if target_product else keyword)
    input_mode = artifact.get("input_mode", "keyword")

    cards = [
        ImageBriefCard(
            slot="主图文案方向",
            objective="第一眼让用户知道产品主卖点，不跟竞品挤成一团",
            headline=f"主打 {primary_focus}",
            subheadline="画面要干净，卖点要能一眼读懂",
            visual_focus="产品主体占画面中心，避免过多装饰元素抢主角",
            must_show=[primary_focus, "产品主体", "清晰可读的核心文案"],
            overlays=["一句主标题", "一条结果型短句"],
            avoid=["过度堆字", "廉价促销贴纸", "杂乱背景"],
        ),
        ImageBriefCard(
            slot="副图 1 - 核心卖点拆解",
            objective="把第一主卖点拆成更具体的结果和结构细节",
            headline=f"围绕 {primary_focus} 讲结果",
            subheadline=f"再补 {secondary_focus}，别只写参数",
            visual_focus="用局部放大或结构标注把关键细节拍清楚",
            must_show=[primary_focus, secondary_focus],
            overlays=["1 个主卖点标题", "2-3 个短标签"],
            avoid=["一屏塞太多参数", "没有层次的说明图"],
        ),
        ImageBriefCard(
            slot="副图 2 - 场景与人群",
            objective="把产品放进真实使用画面里，降低理解成本",
            headline="让用户脑补出使用场景",
            subheadline=f"重点围绕 {secondary_focus}",
            visual_focus="真人或真实场景优先，突出使用动作和环境关系",
            must_show=[secondary_focus, "真实场景", "人群/使用动作"],
            overlays=["场景标题", "一句场景收益说明"],
            avoid=["纯摆拍没有用途", "场景和卖点脱节"],
        ),
        ImageBriefCard(
            slot="副图 3 - 细节/信任收口",
            objective="补足材质、做工、口碑或服务感，完成价值感收口",
            headline=f"把 {tertiary_focus} 和信任点补齐",
            subheadline="让价格感和品质感对得上",
            visual_focus="近景细节、材质特写、结构对比都可以，但必须干净利落",
            must_show=[tertiary_focus, "材质/做工细节", "信任标签或口碑要素"],
            overlays=["材质/结构标题", "1 条信任短句"],
            avoid=["模糊特写", "太像说明书截图"],
        ),
    ]

    if input_mode == "asin" and target_product:
        cards[0].headline = f"这款单品先打 {primary_focus}"
        cards[1].subheadline = f"把目标单品的 {secondary_focus} 讲成具体优势，不要回到泛品类话术"
        cards[3].objective = "把目标单品为什么值得选它收住，不要做成泛类目介绍图"

    brief = ImageBriefContent(
        brief_title=f"{headline_seed} - 图片工作流 v1 Brief",
        product_focus=f"围绕 {primary_focus}、{secondary_focus} 和真实使用体验组织视觉表达。",
        visual_direction=(
            "主视觉强调结果感，副图强调拆解、场景和信任。"
            " 画面要像电商卖货图，不要像课堂 PPT。"
        ),
        asset_notes=_dedupe(
            [
                f"优先沿用当前搜索关键词：{keyword}",
                f"主图先打 {primary_focus}，副图再展开 {secondary_focus} 和 {tertiary_focus}",
                "文案覆盖建议控制在短句级，别整屏大段文字",
                "如后续接图片生成或设计师执行，可直接按卡片逐张出图",
            ],
            limit=4,
        ),
        cards=cards,
    )

    meta = persist_image_brief_artifact(
        record_id=request.record_id,
        keyword=keyword,
        source_listings_file=listings_file,
        brief=brief,
        base_dir=base_dir,
        source_copy_file=copy_file,
    )
    return ImageBriefResponse(brief=brief, meta=meta)
