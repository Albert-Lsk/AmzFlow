import json
import tempfile
import unittest
from pathlib import Path

from models import Competitor, CopyRequest
from services.copy_service import generate_copy_response
from storage import persist_search_artifacts


class TestCopyService(unittest.TestCase):
    def test_generate_copy_response_from_saved_search(self):
        competitors = [
            Competitor(
                id=1,
                title="Desk Lamp",
                price="$29.99",
                rating="4.7",
                review_count="1,245",
                image_url="https://example.com/lamp.jpg",
                product_url="https://example.com/lamp",
                description="desc",
                features=["Stepless dimming", "Touch control", "USB charging port"],
            ),
            Competitor(
                id=2,
                title="LED Lamp",
                price="$24.99",
                rating="4.5",
                review_count="860",
                image_url="https://example.com/lamp-2.jpg",
                product_url="https://example.com/lamp-2",
                description="desc",
                features=["Stepless dimming", "Foldable arm", "USB charging port"],
            ),
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            meta = persist_search_artifacts(
                keyword="desk lamp",
                num_competitors=2,
                competitors=competitors,
                base_dir=Path(temp_dir),
            )
            response = generate_copy_response(CopyRequest(record_id=meta.record_id, style="conversion"), base_dir=Path(temp_dir))

            self.assertEqual(response.copy_content.style, "conversion")
            self.assertEqual(response.copy_content.style_label, "转化优先")
            self.assertEqual(len(response.copy_content.title_options), 4)
            self.assertEqual(len(response.copy_content.bullets), 5)
            self.assertTrue(response.copy_content.amazon_title)
            self.assertTrue(response.copy_content.description_paragraph)
            self.assertTrue(response.copy_content.search_term_seeds)
            self.assertTrue(response.copy_content.bullets[0].proof_hint)
            self.assertTrue(response.copy_content.bullets[0].scenario)
            self.assertEqual(response.meta.output_file, f"data/outputs/{meta.record_id}-copy.json")
            self.assertEqual(response.meta.style, "conversion")

            copy_file = Path(temp_dir) / response.meta.output_file
            self.assertTrue(copy_file.exists())
            payload = json.loads(copy_file.read_text(encoding="utf-8"))
            self.assertEqual(payload["record_id"], meta.record_id)
            self.assertEqual(payload["copy"]["style"], "conversion")
            self.assertEqual(payload["source_listings_file"], meta.listings_file)

    def test_generate_copy_response_uses_target_product_for_asin_mode(self):
        target_product = Competitor(
            id=1,
            title="Rechargeable SUP Pump",
            price="$129.99",
            rating="4.7",
            review_count="566",
            image_url="https://example.com/target.jpg",
            product_url="https://www.amazon.com/dp/B0CXXXNXTT",
            description="desc",
            features=["Rechargeable battery", "20 PSI auto-off", "Deflation mode"],
        )
        competitors = [
            Competitor(
                id=2,
                title="Competitor Pump",
                price="$99.99",
                rating="4.3",
                review_count="320",
                image_url="https://example.com/lamp.jpg",
                product_url="https://www.amazon.com/dp/B0AAAAAA11",
                description="desc",
                features=["12V adapter", "20 PSI auto-off", "Carry bag"],
            )
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            meta = persist_search_artifacts(
                keyword="B0CXXXNXTT",
                num_competitors=1,
                competitors=competitors,
                input_mode="asin",
                target_product=target_product,
                base_dir=Path(temp_dir),
            )
            response = generate_copy_response(CopyRequest(record_id=meta.record_id, style="balanced"), base_dir=Path(temp_dir))

            self.assertEqual(response.copy_content.input_mode, "asin_focus")
            self.assertIn("Rechargeable battery", " ".join(response.copy_content.title_options))
            self.assertIn("单品", " ".join(response.copy_content.differentiation_notes))
            self.assertEqual(response.meta.input_mode, "asin_focus")


if __name__ == "__main__":
    unittest.main()
