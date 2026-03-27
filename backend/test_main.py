import unittest
from os import environ
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from main import app, get_cors_origins

client = TestClient(app)


class TestAmzFlowLogic(unittest.IsolatedAsyncioTestCase):
    def test_get_cors_origins_defaults_to_wildcard(self):
        with patch.dict(environ, {}, clear=True):
            self.assertEqual(get_cors_origins(), ["*"])

    def test_get_cors_origins_supports_comma_separated_values(self):
        with patch.dict(environ, {"CORS_ALLOW_ORIGINS": "https://a.example.com/, https://b.example.com"}, clear=True):
            self.assertEqual(get_cors_origins(), ["https://a.example.com", "https://b.example.com"])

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
                "amazon_title": "Laptop Stand｜主打稳固支撑，把桌面效率说清楚",
                "title_options": [
                    "Laptop Stand｜主打稳固支撑，把桌面效率说清楚",
                    "Laptop Stand｜先讲稳固，再讲效率",
                    "Laptop Stand｜办公桌面更稳更顺手",
                    "Laptop Stand｜把结构和场景讲透",
                ],
                "hero_hook": "围绕稳固支撑组织卖点。",
                "target_audience": "适合桌面办公用户。",
                "positioning": "按类目竞争方式写。",
                "key_angles": ["angle1", "angle2", "angle3"],
                "bullets": [
                    {"heading": "核心收益", "body": "b1", "proof_hint": "p1", "scenario": "s1"},
                    {"heading": "体验细节", "body": "b2", "proof_hint": "p2", "scenario": "s2"},
                    {"heading": "场景适配", "body": "b3", "proof_hint": "p3", "scenario": "s3"},
                    {"heading": "信任证明", "body": "b4", "proof_hint": "p4", "scenario": "s4"},
                    {"heading": "下单推动", "body": "b5", "proof_hint": "p5", "scenario": "s5"},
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
        self.assertEqual(response.json()["copy"]["amazon_title"], "Laptop Stand｜主打稳固支撑，把桌面效率说清楚")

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

    @patch("main.get_search_history")
    def test_history_list_success(self, mock_history_service):
        mock_history_service.return_value = {
            "items": [
                {
                    "record_id": "demo",
                    "keyword": "laptop stand",
                    "saved_at": "2026-03-27T10:00:00+00:00",
                    "input_mode": "keyword",
                    "target_asin": None,
                    "total_competitors": 3,
                    "listings_file": "data/listings/demo.json",
                    "output_file": "data/outputs/demo.json",
                    "has_copy": True,
                    "copy_output_file": "data/outputs/demo-copy.json",
                    "copy_style": "balanced",
                    "copy_generated_at": "2026-03-27T10:05:00+00:00",
                    "title_preview": "Demo title",
                }
            ]
        }

        response = client.get("/api/history")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["items"][0]["record_id"], "demo")

    @patch("main.get_history_record")
    def test_history_detail_success(self, mock_history_detail):
        mock_history_detail.return_value = {
            "search": {
                "input_mode": "keyword",
                "target_product": None,
                "competitors": [],
                "meta": {
                    "record_id": "demo",
                    "keyword": "laptop stand",
                    "saved_at": "2026-03-27T10:00:00+00:00",
                    "num_competitors": 3,
                    "input_mode": "keyword",
                    "target_asin": None,
                    "total_competitors": 3,
                    "listings_file": "data/listings/demo.json",
                    "output_file": "data/outputs/demo.json",
                },
            },
            "copy": None,
            "copy_meta": None,
            "image_brief": None,
            "image_meta": None,
        }

        response = client.get("/api/history/demo")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["search"]["meta"]["record_id"], "demo")

    @patch("main.generate_image_brief_response")
    def test_generate_image_brief_success(self, mock_image_service):
        mock_image_service.return_value = {
            "brief": {
                "brief_title": "Demo brief",
                "product_focus": "围绕卖点组织视觉表达。",
                "visual_direction": "主视觉强调结果感。",
                "asset_notes": ["note1"],
                "cards": [
                    {
                        "slot": "主图文案方向",
                        "objective": "说明主图要做什么",
                        "headline": "主打卖点",
                        "subheadline": "补一句说明",
                        "visual_focus": "主体居中",
                        "must_show": ["卖点"],
                        "overlays": ["标题"],
                        "avoid": ["贴纸"],
                    }
                ],
            },
            "meta": {
                "record_id": "demo",
                "source_listings_file": "data/listings/demo.json",
                "source_copy_file": "data/outputs/demo-copy.json",
                "output_file": "data/outputs/demo-image-brief.json",
                "generated_at": "2026-03-27T10:10:00+00:00",
                "mode": "template",
            },
        }

        response = client.post("/api/image-brief", json={"record_id": "demo"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["brief"]["brief_title"], "Demo brief")


if __name__ == "__main__":
    unittest.main()
