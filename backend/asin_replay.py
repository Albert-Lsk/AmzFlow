import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

from scraper import scrape_amazon_competitors, scrape_single_product
from services.competitor_service import (
    _build_related_queries,
    _dedupe_competitors,
    _extract_asin,
    _extract_brand,
    _score_competitor,
    _select_diverse_competitors,
)
from storage import PROJECT_ROOT

DEFAULT_KEYWORDS = [
    "desk lamp",
    "laptop stand",
    "water bottle",
    "air fryer liner",
    "paddle board pump",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Replay real ASIN samples and evaluate current recall quality")
    parser.add_argument(
        "--keywords",
        nargs="*",
        default=DEFAULT_KEYWORDS,
        help="Keywords used to discover real ASIN samples",
    )
    parser.add_argument(
        "--discover-per-keyword",
        type=int,
        default=1,
        help="How many ASINs to discover from each keyword",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="How many competitors to keep in each replay result",
    )
    parser.add_argument(
        "--fetch-limit",
        type=int,
        default=16,
        help="How many raw candidates to fetch per query",
    )
    return parser.parse_args()


def _build_summary_metrics(target_title: str, target_brand: str | None, scored_items: list[dict]) -> dict:
    if not scored_items:
        return {
            "competitor_count": 0,
            "same_brand_count": 0,
            "average_score": 0.0,
            "target_title": target_title,
        }

    return {
        "competitor_count": len(scored_items),
        "same_brand_count": sum(1 for item in scored_items if item["brand"] == target_brand and target_brand),
        "average_score": round(sum(item["score"] for item in scored_items) / len(scored_items), 2),
        "target_title": target_title,
    }


async def _discover_sample_asins(keywords: list[str], discover_per_keyword: int) -> list[dict]:
    samples: list[dict] = []
    seen_asins: set[str] = set()

    for keyword in keywords:
        results = await scrape_amazon_competitors(keyword, max(discover_per_keyword * 3, discover_per_keyword))
        picked = 0
        for result in results:
            asin = _extract_asin(result.product_url)
            if not asin or asin in seen_asins:
                continue
            seen_asins.add(asin)
            samples.append({"keyword": keyword, "asin": asin, "seed_title": result.title})
            picked += 1
            if picked >= discover_per_keyword:
                break

    return samples


async def _replay_one_sample(sample: dict, fetch_limit: int, top_k: int) -> dict:
    asin = sample["asin"]
    target_product = await scrape_single_product(asin)
    if not target_product:
        return {
            "keyword": sample["keyword"],
            "asin": asin,
            "seed_title": sample["seed_title"],
            "error": "target_product_missing",
        }

    queries = _build_related_queries(target_product, asin)
    merged_candidates = []
    query_logs = []
    for query in queries:
        try:
            candidates = await scrape_amazon_competitors(query, fetch_limit)
            query_logs.append({"query": query, "status": "ok", "candidate_count": len(candidates)})
            merged_candidates.extend(candidates)
        except Exception as exc:  # noqa: BLE001
            query_logs.append({"query": query, "status": "error", "reason": str(exc)})

    normalized_candidates = _dedupe_competitors(merged_candidates, excluded_asin=asin)
    target_brand = _extract_brand(target_product.title)
    ranked_candidates = sorted(
        normalized_candidates,
        key=lambda competitor: _score_competitor(competitor, target_product),
        reverse=True,
    )

    selected_candidates = _select_diverse_competitors(ranked_candidates, top_k, target_brand=target_brand)
    scored_items = []
    for competitor in selected_candidates:
        scored_items.append(
            {
                "asin": _extract_asin(competitor.product_url),
                "title": competitor.title,
                "price": competitor.price,
                "score": round(_score_competitor(competitor, target_product), 2),
                "brand": _extract_brand(competitor.title),
                "features": competitor.features[:3],
            }
        )

    return {
        "keyword": sample["keyword"],
        "asin": asin,
        "seed_title": sample["seed_title"],
        "target_title": target_product.title,
        "target_brand": target_brand,
        "queries": queries,
        "query_logs": query_logs,
        "metrics": _build_summary_metrics(target_product.title, target_brand, scored_items),
        "top_competitors": scored_items,
    }


async def main() -> int:
    args = parse_args()
    samples = await _discover_sample_asins(args.keywords, args.discover_per_keyword)
    results = []
    for sample in samples:
        results.append(await _replay_one_sample(sample, args.fetch_limit, args.top_k))

    generated_at = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_path = PROJECT_ROOT / "data" / "outputs" / f"asin-replay-{generated_at}.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": generated_at,
        "keywords": args.keywords,
        "discover_per_keyword": args.discover_per_keyword,
        "top_k": args.top_k,
        "fetch_limit": args.fetch_limit,
        "results": results,
    }
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    for item in results:
        print(f"[sample] {item['asin']} | {item.get('target_title', item.get('seed_title', 'unknown'))}")
        if item.get("error"):
            print(f"  error: {item['error']}")
            continue
        print(f"  queries: {', '.join(item['queries'])}")
        print(
            "  metrics:",
            f"count={item['metrics']['competitor_count']}",
            f"same_brand={item['metrics']['same_brand_count']}",
            f"avg_score={item['metrics']['average_score']}",
        )
        for index, competitor in enumerate(item["top_competitors"], start=1):
            print(
                f"    {index}. {competitor['asin']} | {competitor['score']} | {competitor['title'][:100]} | {competitor['price']}"
            )

    print(f"[saved] {output_path.relative_to(PROJECT_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
