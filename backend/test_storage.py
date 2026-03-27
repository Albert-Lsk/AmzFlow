import json
import tempfile
import unittest
from pathlib import Path

from models import Competitor, CopyContent
from storage import list_search_history, load_search_artifact, persist_copy_artifact, persist_search_artifacts


class TestStorage(unittest.TestCase):
    def build_competitor(self, asin: str = "ASIN1", title: str = "Demo Product") -> Competitor:
        return Competitor(
            id=1,
            title=title,
            price="$19.99",
            rating="4.5",
            review_count="120",
            image_url="https://example.com/a.jpg",
            product_url=f"https://www.amazon.com/dp/{asin}",
            description="desc",
            features=["f1", "f2", "f3"],
        )

    def test_persist_search_artifacts(self):
        competitors = [self.build_competitor()]

        with tempfile.TemporaryDirectory() as temp_dir:
            meta = persist_search_artifacts(
                keyword="Laptop Stand",
                num_competitors=1,
                competitors=competitors,
                base_dir=Path(temp_dir),
            )

            listings_file = Path(temp_dir) / meta.listings_file
            output_file = Path(temp_dir) / meta.output_file

            self.assertTrue(listings_file.exists())
            self.assertTrue(output_file.exists())

            listings_payload = json.loads(listings_file.read_text(encoding="utf-8"))
            output_payload = json.loads(output_file.read_text(encoding="utf-8"))

            self.assertEqual(listings_payload["keyword"], "Laptop Stand")
            self.assertEqual(listings_payload["input_mode"], "keyword")
            self.assertIsNone(listings_payload["target_product"])
            self.assertEqual(listings_payload["competitors"][0]["title"], "Demo Product")
            self.assertEqual(meta.input_mode, "keyword")
            self.assertEqual(meta.total_competitors, 1)
            self.assertEqual(output_payload["competitor_count"], 1)
            self.assertEqual(output_payload["input_mode"], "keyword")
            self.assertEqual(output_payload["highlights"][0]["top_features"], ["f1", "f2", "f3"])

    def test_load_and_persist_copy_artifact(self):
        competitors = [self.build_competitor()]

        with tempfile.TemporaryDirectory() as temp_dir:
            search_meta = persist_search_artifacts(
                keyword="Laptop Stand",
                num_competitors=1,
                competitors=competitors,
                base_dir=Path(temp_dir),
            )
            payload, listings_file = load_search_artifact(search_meta.record_id, base_dir=Path(temp_dir))
            self.assertEqual(payload["keyword"], "Laptop Stand")
            self.assertEqual(listings_file, search_meta.listings_file)

            copy_meta = persist_copy_artifact(
                record_id=search_meta.record_id,
                keyword="Laptop Stand",
                source_listings_file=search_meta.listings_file,
                copy=CopyContent(
                    style="balanced",
                    style_label="平衡转化",
                    input_mode="keyword_cluster",
                    amazon_title="Demo",
                    title_options=["t1", "t2", "t3", "t4"],
                    hero_hook="Hook",
                    target_audience="Audience",
                    positioning="Positioning",
                    key_angles=["a1", "a2", "a3"],
                    bullets=[
                        {"heading": "h1", "body": "b1", "proof_hint": "p1", "scenario": "s1"},
                        {"heading": "h2", "body": "b2", "proof_hint": "p2", "scenario": "s2"},
                        {"heading": "h3", "body": "b3", "proof_hint": "p3", "scenario": "s3"},
                        {"heading": "h4", "body": "b4", "proof_hint": "p4", "scenario": "s4"},
                        {"heading": "h5", "body": "b5", "proof_hint": "p5", "scenario": "s5"},
                    ],
                    description_paragraph="desc",
                    search_term_seeds=["s1", "s2"],
                    differentiation_notes=["d1", "d2"],
                    proof_points=["p1"],
                    cta="cta",
                ),
                style="balanced",
                input_mode="keyword_cluster",
                base_dir=Path(temp_dir),
            )

            output_payload = json.loads((Path(temp_dir) / copy_meta.output_file).read_text(encoding="utf-8"))
            self.assertEqual(output_payload["record_id"], search_meta.record_id)
            self.assertEqual(output_payload["copy"]["amazon_title"], "Demo")
            self.assertEqual(output_payload["style"], "balanced")
            self.assertEqual(output_payload["source_listings_file"], search_meta.listings_file)

    def test_list_search_history_includes_copy_state(self):
        competitors = [self.build_competitor(asin="B0AAAAAA11")]

        with tempfile.TemporaryDirectory() as temp_dir:
            search_meta = persist_search_artifacts(
                keyword="Laptop Stand",
                num_competitors=1,
                competitors=competitors,
                base_dir=Path(temp_dir),
            )
            persist_copy_artifact(
                record_id=search_meta.record_id,
                keyword="Laptop Stand",
                source_listings_file=search_meta.listings_file,
                copy=CopyContent(
                    style="feature",
                    style_label="功能拆解",
                    input_mode="keyword_cluster",
                    amazon_title="Feature Title",
                    title_options=["Feature Title", "Alt 2", "Alt 3", "Alt 4"],
                    hero_hook="Hook",
                    target_audience="Audience",
                    positioning="Positioning",
                    key_angles=["a1", "a2", "a3"],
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
                style="feature",
                input_mode="keyword_cluster",
                base_dir=Path(temp_dir),
            )

            history = list_search_history(base_dir=Path(temp_dir))
            self.assertEqual(len(history), 1)
            self.assertEqual(history[0].record_id, search_meta.record_id)
            self.assertTrue(history[0].has_copy)
            self.assertEqual(history[0].copy_style, "feature")
            self.assertEqual(history[0].title_preview, "Feature Title")


if __name__ == "__main__":
    unittest.main()
