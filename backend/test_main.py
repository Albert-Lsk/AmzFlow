import unittest
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from main import app


client = TestClient(app)


class TestAmzFlowLogic(unittest.IsolatedAsyncioTestCase):
    def test_health(self):
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok"})

    @patch("main.get_competitors_response", new_callable=AsyncMock)
    async def test_competitors_success(self, mock_service):
        mock_service.return_value = {
            "input_mode": "keyword",
            "target_product": None,
            "competitors": [
                {
                    "id": 1,
                    "title": "Demo Product",
                    "price": "$19.99",
                    "rating": "4.5",
                    "review_count": "120",
                    "image_url": "https://example.com/a.jpg",
                    "product_url": "https://www.amazon.com/dp/ASIN1",
                    "description": "desc",
                    "features": ["f1", "f2"],
                }
            ],
            "meta": {
                "record_id": "20260319T140000Z_laptop",
                "keyword": "laptop",
                "saved_at": "2026-03-19T14:00:00+00:00",
                "num_competitors": 1,
                "input_mode": "keyword",
                "target_asin": None,
                "total_competitors": 1,
                "listings_file": "data/listings/20260319T140000Z_laptop.json",
                "output_file": "data/outputs/20260319T140000Z_laptop.json",
            },
        }

        response = client.post("/api/competitors", json={"keyword": "laptop", "num_competitors": 1})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["competitors"][0]["title"], "Demo Product")

    @patch("main.get_competitors_response", new_callable=AsyncMock)
    async def test_competitors_not_found(self, mock_service):
        from exceptions import AppError

        mock_service.side_effect = AppError(
            status_code=404,
            code="COMPETITORS_NOT_FOUND",
            message="未找到相关竞品数据",
            details={"keyword": "something"},
        )

        response = client.post("/api/competitors", json={"keyword": "something", "num_competitors": 3})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "COMPETITORS_NOT_FOUND")

    @patch("main.get_competitors_response", new_callable=AsyncMock)
    async def test_competitors_upstream_error(self, mock_service):
        from exceptions import AppError

        mock_service.side_effect = AppError(
            status_code=502,
            code="SCRAPER_UPSTREAM_ERROR",
            message="竞品抓取服务暂时不可用，请稍后重试",
            details={"reason": "timeout"},
        )

        response = client.post("/api/competitors", json={"keyword": "laptop", "num_competitors": 3})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.json()["error"]["code"], "SCRAPER_UPSTREAM_ERROR")

    def test_request_invalid_num(self):
        response = client.post("/api/competitors", json={"keyword": "laptop", "num_competitors": 0})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    def test_request_invalid_keyword(self):
        response = client.post("/api/competitors", json={"keyword": "", "num_competitors": 1})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["error"]["code"], "VALIDATION_ERROR")

    @patch("main.generate_copy_response")
    def test_generate_copy_success(self, mock_copy_service):
        mock_copy_service.return_value = {
            "copy": {
                "style": "balanced",
                "style_label": "平衡转化",
                "input_mode": "keyword_cluster",
                "amazon_title": "Laptop Stand：稳固支撑，把桌面效率说清楚",
                "title_options": [
                    "Laptop Stand：稳固支撑，把桌面效率说清楚",
                    "Laptop Stand：先讲稳固，再讲效率",
                    "Laptop Stand：办公桌面更稳更顺手",
                ],
                "hero_hook": "围绕稳固支撑组织卖点。",
                "target_audience": "适合桌面办公用户。",
                "positioning": "按类目竞争方式写。",
                "key_angles": ["angle1", "angle2", "angle3"],
                "bullets": [
                    {"heading": "核心收益", "body": "b1"},
                    {"heading": "体验细节", "body": "b2"},
                    {"heading": "场景适配", "body": "b3"},
                    {"heading": "信任证明", "body": "b4"},
                    {"heading": "下单推动", "body": "b5"},
                ],
                "description_paragraph": "desc",
                "search_term_seeds": ["s1", "s2"],
                "differentiation_notes": ["d1", "d2"],
                "proof_points": ["p1", "p2"],
                "cta": "cta",
            },
            "meta": {
                "record_id": "demo",
                "source_listings_file": "data/listings/demo.json",
                "output_file": "data/outputs/demo-copy.json",
                "generated_at": "2026-03-19T14:00:00+00:00",
                "mode": "template",
                "style": "balanced",
                "input_mode": "keyword_cluster",
            },
        }

        response = client.post("/api/copy", json={"record_id": "demo", "style": "balanced"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["copy"]["amazon_title"], "Laptop Stand：稳固支撑，把桌面效率说清楚")

    @patch("main.generate_copy_response")
    def test_generate_copy_not_found(self, mock_copy_service):
        from exceptions import AppError

        mock_copy_service.side_effect = AppError(
            status_code=404,
            code="SEARCH_RECORD_NOT_FOUND",
            message="未找到对应的搜索记录，请先完成竞品搜索",
            details={"record_id": "missing"},
        )

        response = client.post("/api/copy", json={"record_id": "missing"})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "SEARCH_RECORD_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
