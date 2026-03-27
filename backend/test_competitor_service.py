import unittest
from unittest.mock import AsyncMock, patch

from exceptions import ScraperRequestError
from models import Competitor, CompetitorRequest
from services.competitor_service import (
    _build_related_queries,
    _extract_brand,
    _score_competitor,
    _select_diverse_competitors,
    get_competitors_response,
)


def build_competitor(
    competitor_id: int,
    title: str,
    asin: str,
    price: str = "$89.99",
    features: list[str] | None = None,
) -> Competitor:
    return Competitor(
        id=competitor_id,
        title=title,
        price=price,
        rating="4.6",
        review_count="300",
        image_url="https://example.com/item.jpg",
        product_url=f"https://www.amazon.com/dp/{asin}",
        description="desc",
        features=features or ["feature a"],
    )


class TestCompetitorService(unittest.IsolatedAsyncioTestCase):
    def test_build_related_queries_prefers_category_phrase(self):
        laptop_target = build_competitor(
            1,
            "Amazon Basics Sturdy and Portable Ergonomic Laptop Stand for Desk, Height Adjustable Riser",
            "B0BLRJ4R8F",
            "$29.99",
            ["Ventilated cooling", "Foldable laptop riser"],
        )
        bottle_target = build_competitor(
            2,
            "Owala FreeSip Insulated Stainless Steel Water Bottle with Straw, BPA-Free Sports Bottle",
            "B085DTZQNZ",
            "$29.97",
            ["Leak proof lid", "Straw spout design"],
        )

        laptop_queries = _build_related_queries(laptop_target, "B0BLRJ4R8F")
        bottle_queries = _build_related_queries(bottle_target, "B085DTZQNZ")

        self.assertEqual(laptop_queries[0], "laptop stand")
        self.assertIn("water bottle", bottle_queries[0])

    def test_score_competitor_penalizes_same_brand_near_duplicate(self):
        target = build_competitor(
            1,
            "Owala FreeSip Insulated Stainless Steel Water Bottle with Straw",
            "B0TARGET01",
            "$29.99",
            ["straw spout", "insulated bottle"],
        )
        same_brand_variant = build_competitor(
            2,
            "Owala FreeSip Insulated Stainless Steel Water Bottle with Straw, 32 Oz",
            "B0SAME0011",
            "$34.99",
            ["straw spout", "insulated bottle"],
        )
        other_brand_competitor = build_competitor(
            3,
            "Insulated Stainless Steel Water Bottle with Straw Lid",
            "B0OTHER001",
            "$27.99",
            ["straw lid", "insulated bottle"],
        )

        self.assertLess(_score_competitor(same_brand_variant, target), _score_competitor(other_brand_competitor, target))

    def test_select_diverse_competitors_prefers_brand_diversity(self):
        ranked_candidates = [
            build_competitor(1, "Simple Modern Water Bottle 24oz", "B0AAA11111"),
            build_competitor(2, "Simple Modern Water Bottle 32oz", "B0AAA22222"),
            build_competitor(3, "Powcan Insulated Water Bottle", "B0BBB11111"),
            build_competitor(4, "Hydro Flask Water Bottle", "B0CCC11111"),
        ]

        selected = _select_diverse_competitors(ranked_candidates, 3)

        self.assertEqual(len(selected), 3)
        brands = [_extract_brand(item.title) for item in selected]
        self.assertEqual(len(set(brands)), 3)
        self.assertIn("powcan", brands)
        self.assertIn("hydro", brands)

    def test_select_diverse_competitors_pushes_target_brand_variants_back(self):
        ranked_candidates = [
            build_competitor(1, "Owala FreeSip Water Bottle 24oz", "B0AAA11111"),
            build_competitor(2, "Owala FreeSip Water Bottle 32oz", "B0AAA22222"),
            build_competitor(3, "Simple Modern Water Bottle", "B0BBB11111"),
            build_competitor(4, "Stanley Water Bottle", "B0CCC11111"),
        ]

        selected = _select_diverse_competitors(ranked_candidates, 3, target_brand="owala")

        self.assertEqual(selected[0].title, "Simple Modern Water Bottle")
        self.assertEqual(selected[1].title, "Stanley Water Bottle")
        self.assertEqual(selected[2].title, "Owala FreeSip Water Bottle 24oz")

    @patch("services.competitor_service.persist_search_artifacts")
    @patch("services.competitor_service.scrape_amazon_competitors", new_callable=AsyncMock)
    async def test_keyword_mode_returns_competitor_pool(self, mock_scrape, mock_persist):
        mock_scrape.return_value = [
            build_competitor(1, "Desk Lamp A", "AAA1111111", "$19.99", ["touch control"]),
            build_competitor(2, "Desk Lamp B", "BBB2222222", "$21.99", ["foldable arm"]),
        ]
        mock_persist.return_value = {
            "record_id": "demo",
            "keyword": "desk lamp",
            "saved_at": "2026-03-19T14:00:00+00:00",
            "num_competitors": 2,
            "input_mode": "keyword",
            "target_asin": None,
            "total_competitors": 2,
            "listings_file": "data/listings/demo.json",
            "output_file": "data/outputs/demo.json",
        }

        response = await get_competitors_response(CompetitorRequest(keyword="desk lamp", num_competitors=2))

        self.assertEqual(response.input_mode, "keyword")
        self.assertIsNone(response.target_product)
        self.assertEqual(len(response.competitors), 2)
        mock_scrape.assert_awaited_once_with(keyword="desk lamp", num_competitors=2)

    @patch("services.competitor_service.persist_search_artifacts")
    @patch("services.competitor_service.scrape_single_product", new_callable=AsyncMock)
    @patch("services.competitor_service.scrape_amazon_competitors", new_callable=AsyncMock)
    async def test_asin_mode_uses_multiple_queries_and_ranks_related_products_first(
        self,
        mock_scrape,
        mock_single,
        mock_persist,
    ):
        mock_single.return_value = build_competitor(
            1,
            "OutdoorMaster Electric Paddle Board Pump Rechargeable",
            "B0CXXXNXTT",
            "$89.99",
            ["20 PSI auto-off", "Rechargeable battery", "Deflation mode"],
        )
        mock_scrape.side_effect = [
            [
                build_competitor(
                    2,
                    "CoolSea Electric Paddle Board Pump Rechargeable 20 PSI",
                    "B0AAAAAA11",
                    "$84.99",
                    ["20 PSI auto-off", "Rechargeable battery"],
                ),
                build_competitor(
                    3,
                    "OutdoorMaster Portable SUP Pump 16 PSI",
                    "B0BBBBBB22",
                    "$69.99",
                    ["16 PSI", "car adapter"],
                ),
                build_competitor(
                    4,
                    "Camping Lantern Light",
                    "B0CCCCCC33",
                    "$29.99",
                    ["hanging hook"],
                ),
            ],
            [
                build_competitor(
                    5,
                    "Aqua Marina Electric Paddle Board Pump 20 PSI",
                    "B0DDDDDD44",
                    "$88.99",
                    ["20 PSI auto-off", "deflation mode"],
                )
            ],
            [],
            [],
            [],
        ]
        mock_persist.return_value = {
            "record_id": "demo",
            "keyword": "B0CXXXNXTT",
            "saved_at": "2026-03-19T14:00:00+00:00",
            "num_competitors": 2,
            "input_mode": "asin",
            "target_asin": "B0CXXXNXTT",
            "total_competitors": 2,
            "listings_file": "data/listings/demo.json",
            "output_file": "data/outputs/demo.json",
        }

        response = await get_competitors_response(CompetitorRequest(keyword="B0CXXXNXTT", num_competitors=2))

        self.assertEqual(response.input_mode, "asin")
        self.assertEqual(response.target_product.title, "OutdoorMaster Electric Paddle Board Pump Rechargeable")
        self.assertEqual(len(response.competitors), 2)
        self.assertEqual(response.competitors[0].title, "CoolSea Electric Paddle Board Pump Rechargeable 20 PSI")
        self.assertEqual(response.competitors[1].title, "Aqua Marina Electric Paddle Board Pump 20 PSI")
        self.assertGreater(mock_scrape.await_count, 1)
        self.assertEqual(mock_scrape.await_args_list[0].kwargs["keyword"], "paddle board pump")
        self.assertEqual(mock_scrape.await_args_list[0].kwargs["num_competitors"], 16)

    @patch("services.competitor_service.persist_search_artifacts")
    @patch("services.competitor_service.scrape_single_product", new_callable=AsyncMock)
    @patch("services.competitor_service.scrape_amazon_competitors", new_callable=AsyncMock)
    async def test_asin_mode_keeps_target_product_when_no_related_competitors(self, mock_scrape, mock_single, mock_persist):
        mock_single.return_value = build_competitor(
            1,
            "Target Pump",
            "B0CXXXNXTT",
            "$89.99",
            ["target feature"],
        )
        mock_scrape.return_value = []
        mock_persist.return_value = {
            "record_id": "demo",
            "keyword": "B0CXXXNXTT",
            "saved_at": "2026-03-19T14:00:00+00:00",
            "num_competitors": 0,
            "input_mode": "asin",
            "target_asin": "B0CXXXNXTT",
            "total_competitors": 0,
            "listings_file": "data/listings/demo.json",
            "output_file": "data/outputs/demo.json",
        }

        response = await get_competitors_response(CompetitorRequest(keyword="B0CXXXNXTT", num_competitors=3))

        self.assertEqual(response.input_mode, "asin")
        self.assertIsNotNone(response.target_product)
        self.assertEqual(response.target_product.title, "Target Pump")
        self.assertEqual(response.competitors, [])

    @patch("services.competitor_service.persist_search_artifacts")
    @patch("services.competitor_service.scrape_single_product", new_callable=AsyncMock)
    @patch("services.competitor_service.scrape_amazon_competitors", new_callable=AsyncMock)
    async def test_asin_mode_skips_failed_queries_if_other_queries_succeed(self, mock_scrape, mock_single, mock_persist):
        mock_single.return_value = build_competitor(
            1,
            "Amazon Basics Sturdy and Portable Ergonomic Laptop Stand for Desk, Height Adjustable Riser",
            "B0BLRJ4R8F",
            "$29.99",
            ["Ventilated cooling", "Foldable laptop riser"],
        )
        call_count = {"value": 0}

        async def fake_scrape(*args, **kwargs):
            call_count["value"] += 1
            if call_count["value"] == 1:
                raise ScraperRequestError("timeout")
            if call_count["value"] == 2:
                return [build_competitor(2, "Foldable Laptop Stand for Desk", "B0AAAAAA11", "$24.99", ["laptop riser"])]
            return []

        mock_scrape.side_effect = fake_scrape
        mock_persist.return_value = {
            "record_id": "demo",
            "keyword": "B0BLRJ4R8F",
            "saved_at": "2026-03-27T15:00:00+00:00",
            "num_competitors": 1,
            "input_mode": "asin",
            "target_asin": "B0BLRJ4R8F",
            "total_competitors": 1,
            "listings_file": "data/listings/demo.json",
            "output_file": "data/outputs/demo.json",
        }

        response = await get_competitors_response(CompetitorRequest(keyword="B0BLRJ4R8F", num_competitors=1))

        self.assertEqual(len(response.competitors), 1)
        self.assertEqual(response.competitors[0].title, "Foldable Laptop Stand for Desk")


if __name__ == "__main__":
    unittest.main()
