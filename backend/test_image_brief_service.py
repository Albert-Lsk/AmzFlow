import json
import tempfile
import unittest
from pathlib import Path

from models import Competitor, CopyContent, ImageBriefRequest
from services.image_brief_service import generate_image_brief_response
from storage import persist_copy_artifact, persist_search_artifacts


class TestImageBriefService(unittest.TestCase):
    def test_generate_image_brief_response(self):
        competitors = [
            Competitor(
                id=1,
                title="Desk Lamp",
                price="$29.99",
                rating="4.7",
                review_count="1,245",
                image_url="https://example.com/lamp.jpg",
                product_url="https://www.amazon.com/dp/B0AAAAAA11",
                description="desc",
                features=["Stepless dimming", "Touch control", "USB charging port"],
            )
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            meta = persist_search_artifacts(
                keyword="desk lamp",
                num_competitors=1,
                competitors=competitors,
                base_dir=Path(temp_dir),
            )
            persist_copy_artifact(
                record_id=meta.record_id,
                keyword="desk lamp",
                source_listings_file=meta.listings_file,
                copy=CopyContent(
                    style="balanced",
                    style_label="平衡转化",
                    input_mode="keyword_cluster",
                    amazon_title="Desk Lamp｜主打 Stepless dimming",
                    title_options=["a", "b", "c", "d"],
                    hero_hook="hook",
                    target_audience="audience",
                    positioning="positioning",
                    key_angles=["k1", "k2", "k3"],
                    bullets=[
                        {"heading": "h1", "body": "b1"},
                        {"heading": "h2", "body": "b2"},
                        {"heading": "h3", "body": "b3"},
                        {"heading": "h4", "body": "b4"},
                        {"heading": "h5", "body": "b5"},
                    ],
                    description_paragraph="desc",
                    search_term_seeds=["seed"],
                    differentiation_notes=["note"],
                    proof_points=["proof"],
                    cta="cta",
                ),
                style="balanced",
                input_mode="keyword_cluster",
                base_dir=Path(temp_dir),
            )

            response = generate_image_brief_response(ImageBriefRequest(record_id=meta.record_id), base_dir=Path(temp_dir))
            self.assertEqual(len(response.brief.cards), 4)
            self.assertTrue(response.brief.brief_title)
            self.assertEqual(response.meta.output_file, f"data/outputs/{meta.record_id}-image-brief.json")

            brief_file = Path(temp_dir) / response.meta.output_file
            payload = json.loads(brief_file.read_text(encoding="utf-8"))
            self.assertEqual(payload["record_id"], meta.record_id)
            self.assertEqual(payload["source_listings_file"], meta.listings_file)
            self.assertEqual(payload["brief"]["cards"][0]["slot"], "主图文案方向")


if __name__ == "__main__":
    unittest.main()
