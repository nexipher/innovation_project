#!/usr/bin/env python3
"""Unit tests for §14.204 bilingual explanation/consistency rules."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import explanation_consistency_14204_common as C
import numpy as np


class TestTextRules(unittest.TestCase):
    def test_i_label_only_and_boilerplate(self):
        t = "   This is a fake image. The image exhibits underlying characteristic inconsistencies in its features that suggest it is artificially created, despite the absence of obvious artifacts or direct signs of composition. "
        det = C.strip_template(t, "I")
        self.assertEqual(det, "")
        p = C.complete_explanation_profile(t, "I", rec={"official_label": "Fake"})
        self.assertTrue(p["label_only_proxy"])
        self.assertTrue(p["explicit_overall_judgment"])
        self.assertEqual(p["stated_overall_label"], "Fake")

    def test_i_detailed_has_objects_and_evidence(self):
        t = "This is a fake image. The person's mouth looks too rigid and the hairline is blurry; the lighting in the image is inconsistent and the eyes are misaligned."
        p = C.complete_explanation_profile(t, "I", rec={"official_label": "Fake"})
        self.assertFalse(p["label_only_proxy"])
        self.assertTrue(p["has_concrete_content"])
        self.assertTrue(p["has_affirmative_abnormal"])
        self.assertIn("lighting_shadow_reflection", p["evidence_types"])
        self.assertIn("human_face_anatomy", p["evidence_types"])
        self.assertGreaterEqual(p["reliable_spatial_mentions_n"], 0)

    def test_j_negative_and_positive_spatial(self):
        neg = "1. Whether the picture has been tampered with / Description of the tampered area: The picture has not been tampered with. It appears to be a genuine photograph taken directly by a camera. 2. Judgment basis: The lighting and shadows are consistent."
        p = C.complete_explanation_profile(neg, "J", rec={"parsed": {"unified_overall": "Real", "parse_rule": "neg_has_not_been_tampered"}})
        self.assertEqual(p["stated_overall_label"], "Real")
        self.assertTrue(p["has_negative_statement"])
        self.assertFalse(p["has_affirmative_abnormal"])
        self.assertIn("lighting_shadow_reflection", p["evidence_types"])

        pos = "1. Whether the picture has been tampered with / Description of the tampered area: The picture has been tampered with. The tampered area is located in the upper left corner of the image and includes the sky above the building. 2. Judgment basis: The edges are jagged and the shadows are inconsistent."
        p = C.complete_explanation_profile(pos, "J", rec={"parsed": {"unified_overall": "Fake", "parse_rule": "pos_picture_has_been"}})
        self.assertEqual(p["stated_overall_label"], "Fake")
        self.assertTrue(p["has_affirmative_abnormal"])
        self.assertTrue(p["has_object_and_location"])
        self.assertIn("upper_left", p["mapped_directions"])
        self.assertGreaterEqual(p["reliable_spatial_mentions_n"], 1)
        self.assertIn("nature_scene", p["object_terms"])
        self.assertIn("lighting_shadow_reflection", p["evidence_types"])
        self.assertIn("edge_contour_blending", p["evidence_types"])

    def test_negated_left_is_not_left_tamper(self):
        s = "The person on the left shows no signs of tampering and the texture is consistent."
        m = C.analyze_segment(s)
        self.assertFalse(m["affirmative_abnormal"])
        self.assertTrue(m["negative_statement"])
        self.assertEqual(m["modality"], "negated_no_abnormal")
        self.assertIn("left", m["direction_terms"])

    def test_conditional_is_not_affirmative(self):
        s = "If the image were tampered with, the left edge would look inconsistent."
        m = C.analyze_segment(s)
        self.assertFalse(m["affirmative_abnormal"])
        self.assertIn(m["modality"], ("uncertain_or_hypothetical", "uncertain_statement"))

    def test_excluded_candidate(self):
        s = "The lower right corner is natural texture and was excluded, not tampering."
        m = C.analyze_segment(s)
        self.assertFalse(m["affirmative_abnormal"])
        self.assertIn(m["modality"], ("excluded_or_non_edit", "negated_no_abnormal"))

    def test_affirmative_local_objects_and_direction(self):
        s = "画面中央的女性面部存在明显的局部编辑痕迹，发际线和眼睛边缘不自然。"
        m = C.analyze_segment(s)
        self.assertTrue(m["affirmative_abnormal"])
        self.assertTrue(m["affirmative_local_abnormal"])
        self.assertTrue(m["reliable_spatial"])
        self.assertIn("center", m["mapped_directions"])
        self.assertIn("face", m["object_terms"])
        self.assertIn("human_face_anatomy", m["evidence_types"])
        self.assertIn("edge_contour_blending", m["evidence_types"])

    def test_g_verdict_parser(self):
        f = "这张图片整体呈现真实拍摄特征。最终判定图像总体为假，且存在局部编辑。"
        p = C.parse_explicit_judgment(f, "G")
        self.assertEqual(p["stated_overall_label"], "Fake")
        self.assertTrue(p["explicit_overall_judgment"])
        r = "这张照片真实自然，专家分数极低，综合判断该图像为真实拍摄。"
        p = C.parse_explicit_judgment(r, "G")
        self.assertEqual(p["stated_overall_label"], "Real")
        u = "现有证据不足以确认局部是否修改，总体判断为尚不确定。"
        p = C.parse_explicit_judgment(u, "G")
        self.assertEqual(p["stated_overall_label"], "Uncertain")

    def test_multiple_regions_and_spanning(self):
        terms, _ = C.extract_directions("画面左上角和右下角均有异常")
        reg = C.direction_region(terms)
        self.assertIn("upper_left", reg["mapped_terms"])
        self.assertIn("lower_right", reg["mapped_terms"])
        self.assertTrue(reg["multi_region"])
        self.assertIsNotNone(reg["grid"])
        terms, _ = C.extract_directions("画面中部偏右区域")
        reg = C.direction_region(terms)
        self.assertIn("right_center", reg["mapped_terms"])

    def test_spatial_overlap_statuses(self):
        left = C.direction_grid_for_term("left")
        right = C.direction_grid_for_term("right")
        center = C.direction_grid_for_term("center")
        self.assertEqual(C.eval_region_overlap(left, left)["status"], "consistent")
        self.assertEqual(C.eval_region_overlap(left, right)["status"], "contradictory")
        self.assertEqual(C.eval_region_overlap(center, left)["status"], "partial")
        self.assertEqual(C.eval_region_overlap(left, center)["status"], "partial")

    def test_gt_negative_claim(self):
        s = "The tampered area is in the upper left corner with jagged edges."
        m = C.analyze_segment(s)
        r = C.evaluate_mentions_against_target([m], None, gt_negative=True)
        self.assertEqual(r["status"], "contradicts_gt_no_edit")
        s2 = "The image is a genuine photograph with no signs of tampering."
        m2 = C.analyze_segment(s2)
        r2 = C.evaluate_mentions_against_target([m2], None, gt_negative=True)
        self.assertEqual(r2["status"], "consistent_negative")

    def test_template_detection_and_generic_lighting(self):
        t = "The image has inconsistent lighting and unnatural shadows; the texture looks artificial."
        p = C.complete_explanation_profile(t, "I", rec={"official_label": "Fake"})
        self.assertTrue(p["generic_forensic_only"])
        self.assertTrue(p["lighting_shadow_any"])
        self.assertTrue(p["lighting_shadow_generic_clause"])

    def test_paired_binary(self):
        r = C.paired_binary([1, 0, 1, 0], [1, 1, 0, 0])
        self.assertEqual(r["n"], 4)
        self.assertEqual(r["a_only_n"], 1)
        self.assertEqual(r["b_only_n"], 1)
        self.assertAlmostEqual(r["mcnemar_exact_p"], 1.0, places=6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
