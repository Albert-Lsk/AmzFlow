import tempfile
import unittest
from pathlib import Path

from models import Competitor, CopyContent
from services.history_service import get_history_record, get_search_history
from storage import persist_copy_artifact, persist_search_artifacts


class TestHistoryService(unittest.TestCase):
    def test_get_search_history_and_detail(self):
        competitors = [
            Competitor(
                id=1,
                title="Laptop Stand",
                price="$29.99",
                rating="4.7",
                review_count="1,245",
                image_url="https://example.com/a.jpg",
                product_url="https://www.amazon.com/dp/B0AAAAAA11",
                description="desc",
                features=["Adjustable height", "Aluminum alloy", "Foldable design"],
            )
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            meta = persist_search_artifacts(
                keyword="laptop stand",
                num_competitors=1,
                competitors=competitors,
                base_dir=Path(temp_dir),
            )
            persist_copy_artifact(
                record_id=meta.record_id,
                keyword="laptop stand",
                source_listings_file=meta.listings_file,
                copy=CopyContent(
                    style="balanced",
                    style_label="平衡转化",
                    input_mode="keyword_cluster",
                    amazon_title="Laptop Stand｜主打 Adjustable height",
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

            history = get_search_history(base_dir=Path(temp_dir))
            self.assertEqual(len(history.items), 1)
            self.assertTrue(history.items[0].has_copy)

            detail = get_history_record(meta.record_id, base_dir=Path(temp_dir))
            self.assertEqual(detail.search.meta.record_id, meta.record_id)
            self.assertIsNotNone(detail.copy_content)
            self.assertEqual(detail.copy_content.amazon_title, "Laptop Stand｜主打 Adjustable height")
            self.assertEqual(detail.copy_meta.output_file, f"data/outputs/{meta.record_id}-copy.json")


if __name__ == "__main__":
    unittest.main()
