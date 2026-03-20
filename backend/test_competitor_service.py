import unittest
from unittest.mock import AsyncMock, patch

from models import Competitor, CompetitorRequest
from services.competitor_service import get_competitors_response


class TestCompetitorService(unittest.IsolatedAsyncioTestCase):
    @patch("services.competitor_service.persist_search_artifacts")
    @patch("services.competitor_service.scrape_amazon_competitors", new_callable=AsyncMock)
    async def test_keyword_mode_returns_competitor_pool(self, mock_scrape, mock_persist):
        mock_scrape.return_value = [
            Competitor(
                id=1,
                title="Desk Lamp A",
                price="$19.99",
                rating="4.5",
                review_count="100",
                image_url="https://example.com/a.jpg",
                product_url="https://www.amazon.com/dp/AAA1111111",
                description="desc",
                features=["feature a"],
            ),
            Competitor(
                id=2,
                title="Desk Lamp B",
                price="$21.99",
                rating="4.4",
                review_count="80",
                image_url="https://example.com/b.jpg",
                product_url="https://www.amazon.com/dp/BBB2222222",
                description="desc",
                features=["feature b"],
            ),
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
    async def test_asin_mode_splits_target_product_and_competitors(self, mock_scrape, mock_single, mock_persist):
        mock_single.return_value = Competitor(
            id=1,
            title="OutdoorMaster Electric Paddle Board Pump Rechargeable",
            price="$89.99",
            rating="4.8",
            review_count="500",
            image_url="https://example.com/target.jpg",
            product_url="https://www.amazon.com/dp/B0CXXXNXTT",
            description="desc",
            features=["target feature"],
        )
        mock_scrape.return_value = [
            Competitor(
                id=1,
                title="Competitor Pump A",
                price="$79.99",
                rating="4.5",
                review_count="300",
                image_url="https://example.com/a.jpg",
                product_url="https://www.amazon.com/dp/B0AAAAAA11",
                description="desc",
                features=["feature a"],
            ),
            Competitor(
                id=3,
                title="Competitor Pump B",
                price="$69.99",
                rating="4.3",
                review_count="280",
                image_url="https://example.com/b.jpg",
                product_url="https://www.amazon.com/dp/B0BBBBBB22",
                description="desc",
                features=["feature b"],
            ),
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
        self.assertIsNotNone(response.target_product)
        self.assertEqual(response.target_product.title, "OutdoorMaster Electric Paddle Board Pump Rechargeable")
        self.assertEqual(len(response.competitors), 2)
        self.assertEqual(response.competitors[0].title, "Competitor Pump A")
        mock_single.assert_awaited_once_with("B0CXXXNXTT")
        mock_scrape.assert_awaited_once_with(keyword="electric paddle pump", num_competitors=12)

    @patch("services.competitor_service.persist_search_artifacts")
    @patch("services.competitor_service.scrape_single_product", new_callable=AsyncMock)
    @patch("services.competitor_service.scrape_amazon_competitors", new_callable=AsyncMock)
    async def test_asin_mode_keeps_target_product_when_no_related_competitors(self, mock_scrape, mock_single, mock_persist):
        mock_single.return_value = Competitor(
            id=1,
            title="Target Pump",
            price="$89.99",
            rating="4.8",
            review_count="500",
            image_url="https://example.com/target.jpg",
            product_url="https://www.amazon.com/dp/B0CXXXNXTT",
            description="desc",
            features=["target feature"],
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


if __name__ == "__main__":
    unittest.main()
