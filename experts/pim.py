"""PIM local-anomaly expert adapter.

PIM (ChenqiKONG/PIM) returns a manipulation-probability map only: it has no
image-level score and no confidence map.  This adapter therefore records the
map and its high-response region as the evidence, never inventing a score.

The official checkpoint and repository live outside this project.  The model
is loaded lazily because the PIM checkout needs its own mmcv site-packages;
both paths are configurable through PIM_HOME / PIM_VENV_SITE / PIM_WEIGHTS.
"""

from __future__ import annotations

import hashlib
import os
import sys
import tempfile
import time
from typing import Dict, List, Optional

import numpy as np

from experts.base import BaseExpert, ExpertResult
from experts.external_base import sha256_file
from experts.device import resolve_device

HIGH = 0.5
RECIPE_VERSION = "pim-v1"
DEFAULT_REPO = "/root/autodl-tmp/third_party/pim/repo"
DEFAULT_VENV_SITE = (
    "/root/autodl-tmp/third_party/pim/venv/lib/python3.12/site-packages")
DEFAULT_WEIGHTS = "/root/autodl-tmp/third_party/pim/weights/ckpt.pth"


def _bbox_from_map(prob: np.ndarray) -> tuple[list[int], str]:
    """High-response bounding box, with a peak-context fallback."""
    height, width = prob.shape[:2]
    high_y, high_x = np.where(prob >= HIGH)
    if high_y.size:
        ymin, ymax = int(high_y.min()), int(high_y.max()) + 1
        xmin, xmax = int(high_x.min()), int(high_x.max()) + 1
        pad = max(4, int(round(min(ymax - ymin, xmax - xmin) * 0.05)))
        ymin, xmin = max(0, ymin - pad), max(0, xmin - pad)
        ymax, xmax = min(height, ymax + pad), min(width, xmax + pad)
        return [ymin, xmin, ymax, xmax], "anomaly_region"
    peak_y, peak_x = np.unravel_index(int(np.argmax(prob)), prob.shape)
    side = max(128, int(round(min(height, width) * 0.5)))
    side = max(1, min(side, height, width))
    ymin = max(0, min(height - side, int(round(peak_y - side / 2))))
    xmin = max(0, min(width - side, int(round(peak_x - side / 2))))
    return [ymin, xmin, ymin + side, xmin + side], "anomaly_peak"


def _norm_bbox(bbox: List[int], width: int, height: int) -> List[int]:
    ymin, xmin, ymax, xmax = bbox
    return [
        int(round(ymin / max(1, height) * 1000)),
        int(round(xmin / max(1, width) * 1000)),
        int(round(ymax / max(1, height) * 1000)),
        int(round(xmax / max(1, width) * 1000)),
    ]


class PIMExpert(BaseExpert):
    """Map-only local manipulation expert."""

    source_name = "pim_expert"
    evidence_name = "pim_local_anomaly"
    counter_explanation = (
        "PIM 的异常热图只表示局部异常候选；它没有图级分数、没有置信图，"
        "也不能证明某次具体编辑操作。")

    def __init__(self, weights_path: Optional[str] = None,
                 repo: Optional[str] = None, venv_site: Optional[str] = None,
                 device: Optional[str] = None,
                 results_dir: Optional[str] = None, cache: bool = True,
                 enabled: bool = True):
        self.weights_path = (weights_path or os.environ.get("PIM_WEIGHTS")
                             or DEFAULT_WEIGHTS)
        self.repo = repo or os.environ.get("PIM_HOME") or DEFAULT_REPO
        self.venv_site = (venv_site or os.environ.get("PIM_VENV_SITE")
                          or DEFAULT_VENV_SITE)
        self.device = resolve_device(device)
        self.results_dir = (results_dir or os.environ.get("PIM_RESULTS")
                            or os.path.join("sft_data", "pim_raw"))
        self.cache = cache
        self.enabled = enabled
        self._model = None
        self._last_map: Optional[np.ndarray] = None
        self._timings: List[dict] = []

    # -- availability / provenance -------------------------------------
    def unavailable_reason(self) -> str:
        if not self.enabled:
            return f"{self.source_name} 已停用"
        if not self.weights_path or not os.path.isfile(self.weights_path):
            return f"{self.source_name}：权重文件不存在 {self.weights_path}"
        if not os.path.isfile(os.path.join(self.repo, "PIM.py")):
            return f"{self.source_name}：未找到 {self.repo}/PIM.py"
        if not os.path.isdir(self.venv_site):
            return f"{self.source_name}：未找到隔离环境 {self.venv_site}"
        return ""

    def provenance(self) -> dict:
        return {
            "path": self.weights_path,
            "sha256": sha256_file(self.weights_path),
            "size_bytes": os.path.getsize(self.weights_path),
            "source": "ChenqiKONG/PIM",
            "licence": "author repository licence; weights not redistributed",
        }

    def preload(self) -> None:
        self._load()

    # -- model ---------------------------------------------------------
    def _load(self):
        if self._model is not None:
            return
        for path in (self.repo, self.venv_site):
            if path and path not in sys.path:
                sys.path.append(path)
        import torch
        from PIM import PIM_model

        started = time.perf_counter()
        model = PIM_model(pretrained=False)
        state = torch.load(self.weights_path, map_location="cpu", weights_only=True)
        state = {key[len("module."):] if key.startswith("module.") else key: value
                 for key, value in state.items()}
        model.load_state_dict(state, strict=True)
        model.to(self.device).eval()
        self._model = model
        self._load_s = round(time.perf_counter() - started, 3)
        self._tensors = len(state)

    def _cache_key(self, img_bgr: np.ndarray) -> str:
        digest = hashlib.sha256()
        digest.update(np.ascontiguousarray(img_bgr).tobytes())
        digest.update(b"|")
        digest.update(self.provenance()["sha256"].encode("ascii"))
        digest.update(f"|{RECIPE_VERSION}|{HIGH}".encode("ascii"))
        return digest.hexdigest()[:24]

    def _cache_path(self, key: str) -> str:
        return os.path.join(self.results_dir, key, "map.npz")

    def _infer(self, img_bgr: np.ndarray) -> np.ndarray:
        self._load()
        import cv2
        import torch
        from skimage import transform

        ori_h, ori_w = img_bgr.shape[:2]
        rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        rgb = transform.resize(rgb, (512, 512))
        mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
        std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
        tensor = ((rgb - mean) / std).transpose(2, 0, 1)
        tensor = torch.from_numpy(tensor.copy()).float().unsqueeze(0).to(self.device)
        with torch.no_grad():
            logits, _boundary, _recon = self._model(tensor)
            prob = torch.nn.functional.softmax(logits, 1)[:, 1].cpu().numpy()[0]
        prob_u8 = cv2.resize((255.0 * prob).astype(np.uint8), (ori_w, ori_h))
        return prob_u8.astype(np.float32) / 255.0

    def _get_map(self, img_bgr: np.ndarray) -> np.ndarray:
        key = self._cache_key(img_bgr)
        path = self._cache_path(key)
        if self.cache and os.path.exists(path):
            return np.load(path)["map_uint8"].astype(np.float32) / 255.0
        started = time.perf_counter()
        prob = self._infer(img_bgr)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        np.savez_compressed(path,
                            map_uint8=np.round(prob * 255.0).astype(np.uint8))
        self._timings.append({"key": key, "elapsed_s": round(
            time.perf_counter() - started, 3)})
        return prob

    # -- evidence ------------------------------------------------------
    def analyze(self, img_patch: np.ndarray) -> ExpertResult:
        reason = self.unavailable_reason()
        if reason:
            raise RuntimeError(reason)
        prob = self._get_map(img_patch)
        self._last_map = prob
        bbox, region_source = _bbox_from_map(prob)
        height, width = prob.shape[:2]
        high = prob >= HIGH
        stats = {
            "anomaly_peak": float(prob.max()),
            "anomaly_mean": float(prob.mean()),
            "high_response_fraction": float(high.mean()),
            "anomaly_peak_normalized_1000": [
                int(round(int(np.unravel_index(int(np.argmax(prob)), prob.shape)[0])
                          / max(1, height - 1) * 1000)),
                int(round(int(np.unravel_index(int(np.argmax(prob)), prob.shape)[1])
                          / max(1, width - 1) * 1000)),
            ],
        }
        bbox_norm = _norm_bbox(bbox, width, height)
        return self._build_result(
            evidence_name=self.evidence_name,
            phenomenon=(
                "PIM 局部异常热图：高响应面积 "
                f"{stats['high_response_fraction']:.4f}，峰值 "
                f"{stats['anomaly_peak']:.4f}；该工具没有图级分数。"),
            reasoning=(
                "PIM 只输出 manipulation probability map，没有图级检测分数或"
                "可靠性图。高响应区域是局部异常候选，必须结合原图内容和区域"
                "位置判断，不能单独证明某次编辑。"),
            strength=float(high.mean()),
            support="Uncertain",
            interpretation_text=(
                "PIM 仅提供热图与高响应区域；没有图级分数，也没有置信图。"
                "亮区是候选，不是证明。"),
            bbox=bbox,
            raw_metric=None,
            score_available=False,
            threshold=HIGH,
            stats=stats,
            map_size=[int(height), int(width)],
            image_size=[int(img_patch.shape[0]), int(img_patch.shape[1])],
            high_response_bbox_xyxy=bbox,
            high_response_bbox_1000=bbox_norm,
            high_response_source=region_source,
        )

    # -- artifacts -----------------------------------------------------
    def region_summary(self, region_pixels: Optional[List[int]] = None,
                       region_normalized: Optional[List[int]] = None,
                       region_source: str = "model_bbox",
                       image_shape: Optional[tuple] = None) -> Dict[str, object]:
        """Summarise the existing PIM map inside a requested or selected region.

        This is a view of the delivered map, not a second model call.  It
        answers two different questions and keeps them separate:

        * how much high response is inside the model's requested bbox;
        * where the PIM map actually responds (its high-response bbox), even
          when that response falls outside the requested bbox.

        If the model gave no bbox, the selected region is PIM's own
        high-response (or peak-context fallback) region and the requested
        region is explicitly None.  Masks and ground truth never enter.
        """
        if self._last_map is None:
            return {}
        import cv2

        source_h, source_w = (tuple(int(v) for v in image_shape[:2])
                              if image_shape is not None else self._last_map.shape[:2])
        map_array = np.asarray(self._last_map, dtype=np.float64)
        if map_array.shape[:2] != (source_h, source_w):
            map_array = cv2.resize(map_array, (source_w, source_h),
                                   interpolation=cv2.INTER_LINEAR)
        high_all = map_array >= HIGH
        high_count = int(high_all.sum())
        if region_pixels is None:
            selected, selection = _bbox_from_map(map_array)
            ymin, xmin, ymax, xmax = selected
            ymin = max(0, min(source_h - 1, ymin))
            xmin = max(0, min(source_w - 1, xmin))
            ymax = max(ymin + 1, min(source_h, ymax))
            xmax = max(xmin + 1, min(source_w, xmax))
            region_source = "expert_high_response" if high_count else "anomaly_peak_fallback"
        else:
            ymin, xmin, ymax, xmax = [int(round(float(v))) for v in region_pixels]
            ymin = max(0, min(source_h - 1, ymin))
            xmin = max(0, min(source_w - 1, xmin))
            ymax = max(ymin + 1, min(source_h, ymax))
            xmax = max(xmin + 1, min(source_w, xmax))
            selection = region_source
        region = map_array[ymin:ymax, xmin:xmax]
        high = region >= HIGH
        summary: Dict[str, object] = {
            "summary_kind": "pim_region",
            "region_source": region_source,
            "selection_source": selection,
            "requested_region_normalized_1000": (
                [int(v) for v in region_normalized]
                if region_pixels is not None and region_normalized is not None
                else None),
            "region_pixels": [ymin, xmin, ymax, xmax],
            "region_normalized_1000": _norm_bbox(
                [ymin, xmin, ymax, xmax], source_w, source_h),
            "pim_high_fraction": float(high.mean()),
            "pim_peak": float(region.max()),
            "pim_mean": float(region.mean()),
            "pim_high_response_fraction_global": float(high_all.mean()),
            "high_response_threshold": HIGH,
            "has_significant_high_response": bool(high_count),
            "high_response_pixels": int(high.sum()),
        }
        if high_count:
            high_y, high_x = np.where(high_all)
            high_bbox = [int(high_y.min()), int(high_x.min()),
                         int(high_y.max()) + 1, int(high_x.max()) + 1]
            inside = int(high_all[ymin:ymax, xmin:xmax].sum())
            summary.update({
                "pim_high_response_bbox_normalized_1000": _norm_bbox(
                    high_bbox, source_w, source_h),
                "pim_high_response_bbox_pixels": high_bbox,
                "pim_high_response_source": "anomaly_region",
                "pim_high_inside_requested_fraction": (
                    float(inside / high_count) if high_count else None),
                "pim_high_response_overlaps_requested": bool(inside),
            })
        else:
            summary.update({
                "pim_high_response_bbox_normalized_1000": None,
                "pim_high_response_bbox_pixels": None,
                "pim_high_response_source": "no_high_response",
                "pim_high_inside_requested_fraction": None,
                "pim_high_response_overlaps_requested": False,
            })
        summary["note"] = (
            "PIM has no image-level score or confidence map. "
            + ("No model bbox was supplied: the selected region is PIM's "
               "own high-response region (or the peak-context fallback when "
               "there is no high response). "
               if region_pixels is None else
               "`requested_region_normalized_1000` is the model-requested "
               "bbox. ")
            + "`pim_high_response_bbox_normalized_1000` is where the PIM map "
            "actually responds and may lie outside that requested bbox. "
            "The response is a candidate, not proof; judge it against the "
            "original content.")
        return summary

    @staticmethod
    def _color(array: np.ndarray) -> np.ndarray:
        import cv2
        return cv2.applyColorMap(
            np.clip(array * 255.0, 0, 255).astype(np.uint8), cv2.COLORMAP_JET)

    def render_artifacts(self, img_patch: np.ndarray) -> dict:
        if self._last_map is None:
            return {}
        return {"anomaly_map": self._color(self._last_map)}

    def delivered_maps(self) -> dict:
        """Read-only view of the last PIM map; PIM has no confidence map."""
        return {"map": self._last_map, "conf": None}

    def render_region_artifacts(self, img_bgr: np.ndarray,
                                region_pixels: Optional[List[int]] = None,
                                region_normalized: Optional[List[int]] = None,
                                context_margin: float = 0.0):
        """Original crop + PIM anomaly crop of the same content region.

        ``context_margin`` expands only the visual crop; the candidate bbox
        and normalized region remain the actual hotspot.
        """
        if self._last_map is None:
            return {}, {}
        import cv2
        from experts.trufor import TruForExpert, expand_context_bbox

        source_h, source_w = img_bgr.shape[:2]
        map_array = self._last_map
        if map_array.shape[:2] != (source_h, source_w):
            map_array = cv2.resize(map_array, (source_w, source_h),
                                   interpolation=cv2.INTER_LINEAR)
        if region_pixels is not None:
            ymin, xmin, ymax, xmax = [int(v) for v in region_pixels]
            region_source = "model_bbox"
        else:
            bbox, region_source = _bbox_from_map(map_array)
            ymin, xmin, ymax, xmax = bbox
        ymin = max(0, min(source_h - 1, ymin))
        xmin = max(0, min(source_w - 1, xmin))
        ymax = max(ymin + 1, min(source_h, ymax))
        xmax = max(xmin + 1, min(source_w, xmax))
        if (ymin, xmin, ymax, xmax) == (0, 0, source_h, source_w):
            region_source = "full_frame"
        if region_normalized is None or region_source in ("anomaly_peak",
                                                          "anomaly_region"):
            region_normalized = _norm_bbox([ymin, xmin, ymax, xmax],
                                           source_w, source_h)
        else:
            region_normalized = [max(0, min(1000, int(v)))
                                 for v in region_normalized]

        actual_pixels = [ymin, xmin, ymax, xmax]
        actual_full = (ymin, xmin, ymax, xmax) == (0, 0, source_h, source_w)
        crop_pixels = expand_context_bbox(
            actual_pixels, source_w, source_h, context_margin)
        cymin, cxmin, cymax, cxmax = crop_pixels
        crop_normalized = [
            int(round(cymin / max(1, source_h) * 1000)),
            int(round(cxmin / max(1, source_w) * 1000)),
            int(round(cymax / max(1, source_h) * 1000)),
            int(round(cxmax / max(1, source_w) * 1000)),
        ]
        context_applied = crop_pixels != actual_pixels
        original = img_bgr[cymin:cymax, cxmin:cxmax].copy()
        anomaly = map_array[cymin:cymax, cxmin:cxmax]
        crop_h, crop_w = original.shape[:2]
        if actual_full:
            area = "full original-image frame"
            suffix = "full frame"
            footer = ("full original-image frame; the two panels share the same "
                      "content size; do not use the frame as a local bbox")
        elif context_applied:
            area = "expanded same-region context crop"
            suffix = "same region + context"
            footer = ("expanded same-region context crop; the actual candidate "
                      "region is inside. The crop adds surrounding context; "
                      "candidate bbox and region statistics remain the actual "
                      "region, not the crop boundary")
        elif region_source in ("anomaly_peak", "anomaly_region"):
            area = "high-response inspection crop"
            suffix = "high-response crop"
            footer = ("high-response inspection crop from the existing PIM map; "
                      "not a second measurement and not a predicted bbox")
        else:
            area = "requested inspection crop"
            suffix = "same region"
            footer = "requested inspection crop; both panels share the same content size"

        panels = (
            ("original_crop", original, f"Original image — {suffix}",
             "ORIGINAL", "SAME CROP", False),
            ("anomaly_map", self._color(anomaly),
             f"PIM anomaly map — {suffix}", "HIGH response (red)",
             "LOW response (blue)", True),
        )
        artifacts: Dict[str, np.ndarray] = {}
        layout: Dict[str, dict] = {}
        for name, content, title, high_label, low_label, colour_bar in panels:
            canvas, content_box, canvas_size = TruForExpert._compose_artifact(
                content, title, high_label, low_label,
                colour_bar=colour_bar, footer=footer)
            artifacts[name] = canvas
            layout[name] = {
                "title": title,
                "content_box": content_box,
                "canvas_size": canvas_size,
                "low_colour": "blue" if colour_bar else None,
                "high_colour": "red" if colour_bar else None,
                "low_label": low_label,
                "high_label": high_label,
                "content_area": area,
                "region_source": region_source,
                "region_pixels": actual_pixels,
                "region_normalized_1000": region_normalized,
                "crop_pixels": crop_pixels,
                "crop_normalized_1000": crop_normalized,
                "context_margin": float(context_margin),
                "context_applied": context_applied,
                "source_size": [source_h, source_w],
                "map_size": [int(map_array.shape[0]), int(map_array.shape[1])],
                "crop_size": [crop_h, crop_w],
            }
        return artifacts, layout

    def render_aligned_evidence(self, img_bgr: np.ndarray,
                                region_pixels: Optional[List[int]] = None,
                                region_normalized: Optional[List[int]] = None,
                                trufor_map: Optional[np.ndarray] = None,
                                trufor_conf: Optional[np.ndarray] = None,
                                context_margin: float = 0.0):
        """Render one aligned evidence board for PIM + prior TruFor maps.

        The crop covers both the model's requested region and PIM's actual
        high-response bbox, so a response outside the requested box remains
        visible.  Every panel uses the same crop and the same two overlays:
        green = requested region, white = PIM high-response bbox.  PIM and
        TruFor maps are views of the measurements already taken; no expert is
        called again.  If TruFor maps are absent, only the two PIM panels are
        returned.
        """
        if self._last_map is None:
            return {}, {}
        import cv2
        from experts.trufor import TruForExpert, expand_context_bbox

        source_h, source_w = img_bgr.shape[:2]

        def _resize(array):
            if array is None:
                return None
            array = np.asarray(array, dtype=np.float64)
            if array.shape[:2] != (source_h, source_w):
                array = cv2.resize(array, (source_w, source_h),
                                   interpolation=cv2.INTER_LINEAR)
            return array

        pim_map = _resize(self._last_map)
        trufor_map = _resize(trufor_map)
        trufor_conf = _resize(trufor_conf)
        high = pim_map >= HIGH
        high_count = int(high.sum())
        if region_pixels is None:
            # No model bbox: focus on PIM's own response.  The PIM-selected
            # region is not a model request, so the green requested-region
            # rectangle is omitted and the layout records requested=None.
            request, selection = _bbox_from_map(pim_map)
            request[0] = max(0, min(source_h - 1, request[0]))
            request[1] = max(0, min(source_w - 1, request[1]))
            request[2] = max(request[0] + 1, min(source_h, request[2]))
            request[3] = max(request[1] + 1, min(source_w, request[3]))
            request_norm = None
            model_requested = False
        else:
            request = [int(round(float(v))) for v in region_pixels]
            request[0] = max(0, min(source_h - 1, request[0]))
            request[1] = max(0, min(source_w - 1, request[1]))
            request[2] = max(request[0] + 1, min(source_h, request[2]))
            request[3] = max(request[1] + 1, min(source_w, request[3]))
            request_norm = (
                [max(0, min(1000, int(v))) for v in region_normalized]
                if region_normalized is not None
                else _norm_bbox(request, source_w, source_h))
            model_requested = True

        if high.any():
            high_y, high_x = np.where(high)
            response = [int(high_y.min()), int(high_x.min()),
                        int(high_y.max()) + 1, int(high_x.max()) + 1]
            response_norm = _norm_bbox(response, source_w, source_h)
        else:
            response = None
            response_norm = None

        if response is None:
            union = list(request)
        else:
            union = [min(request[0], response[0]),
                     min(request[1], response[1]),
                     max(request[2], response[2]),
                     max(request[3], response[3])]
        pad = max(4, int(round(min(union[2] - union[0],
                                   union[3] - union[1]) * 0.05)))
        actual_union = [max(0, union[0] - pad), max(0, union[1] - pad),
                        min(source_h, union[2] + pad),
                        min(source_w, union[3] + pad)]
        if (actual_union[2] <= actual_union[0]
                or actual_union[3] <= actual_union[1]):
            actual_union = [0, 0, source_h, source_w]
        actual_full = actual_union == [0, 0, source_h, source_w]
        union_norm = _norm_bbox(actual_union, source_w, source_h)
        # Expand only the visual board; the requested/response overlays and
        # the candidate region remain the actual boxes above.
        crop_pixels = expand_context_bbox(
            actual_union, source_w, source_h, context_margin)
        ymin, xmin, ymax, xmax = crop_pixels
        crop_normalized = _norm_bbox(crop_pixels, source_w, source_h)
        context_applied = crop_pixels != actual_union
        region_source = (
            "full_frame" if actual_full else
            ("aligned_requested_and_response" if model_requested else
             ("expert_high_response" if high_count else "anomaly_peak_fallback")))
        request_overlay = request if model_requested else None

        def _draw(content: np.ndarray, request_bbox, response_bbox,
                  colourise: bool) -> np.ndarray:
            if colourise:
                content = cv2.applyColorMap(
                    np.clip(content * 255.0, 0, 255).astype(np.uint8),
                    cv2.COLORMAP_JET)
            else:
                content = content.copy()
            height, width = content.shape[:2]

            def _rect(bbox, colour):
                if bbox is None:
                    return
                x0 = max(0, min(width - 1, int(bbox[1]) - xmin))
                y0 = max(0, min(height - 1, int(bbox[0]) - ymin))
                x1 = max(0, min(width - 1, int(bbox[3]) - xmin))
                y1 = max(0, min(height - 1, int(bbox[2]) - ymin))
                if x1 > x0 and y1 > y0:
                    cv2.rectangle(content, (x0, y0), (x1, y1), colour, 2)

            _rect(request_bbox, (0, 255, 0))
            _rect(response_bbox, (255, 255, 255))
            return content

        original = img_bgr[ymin:ymax, xmin:xmax].copy()
        pim_crop = pim_map[ymin:ymax, xmin:xmax]
        panels = [
            ("original_crop", _draw(original, request_overlay, response, False),
             "Original image — aligned crop", "ORIGINAL", "SAME CROP", False),
            ("pim_anomaly_map", _draw(pim_crop, request_overlay, response, True),
             "PIM anomaly map — aligned crop",
             "HIGH response (red)", "LOW response (blue)", True),
        ]
        if trufor_map is not None:
            panels.append(
                ("trufor_anomaly_map",
                 _draw(trufor_map[ymin:ymax, xmin:xmax], request_overlay,
                       response, True),
                 "TruFor anomaly map — aligned crop",
                 "HIGH response (red)", "LOW response (blue)", True))
        if trufor_conf is not None:
            panels.append(
                ("trufor_confidence_map",
                 _draw(trufor_conf[ymin:ymax, xmin:xmax], request_overlay,
                       response, True),
                 "TruFor confidence map — aligned crop",
                 "HIGH reliability (red)", "LOW reliability (blue)", True))

        footer = (
            ("green box = requested region; white box = PIM high-response bbox; "
             "all panels share one content crop" if model_requested else
             "no model bbox: no green requested-region box; white box = PIM "
             "high-response bbox; all panels share one content crop")
            + ("; crop expands the actual region for surrounding context"
               if context_applied else ""))
        artifacts: Dict[str, np.ndarray] = {}
        layout: Dict[str, dict] = {}
        crop_h, crop_w = ymax - ymin, xmax - xmin
        for name, content, title, high_label, low_label, colour_bar in panels:
            canvas, content_box, canvas_size = TruForExpert._compose_artifact(
                content, title, high_label, low_label,
                colour_bar=colour_bar, footer=footer)
            artifacts[name] = canvas
            layout[name] = {
                "title": title,
                "content_box": content_box,
                "canvas_size": canvas_size,
                "low_colour": "blue" if colour_bar else None,
                "high_colour": "red" if colour_bar else None,
                "low_label": low_label,
                "high_label": high_label,
                "content_area": (
                    "full original-image frame" if actual_full
                    else ("aligned requested region + PIM response context crop"
                          if model_requested
                          else "PIM high-response region context crop")),
                "region_source": region_source,
                "region_pixels": actual_union,
                "region_normalized_1000": union_norm,
                "crop_pixels": crop_pixels,
                "crop_normalized_1000": crop_normalized,
                "context_margin": float(context_margin),
                "context_applied": context_applied,
                "model_requested_region": model_requested,
                "requested_region_pixels": request if model_requested else None,
                "requested_region_normalized_1000": request_norm,
                "pim_high_response_bbox_pixels": response,
                "pim_high_response_bbox_1000": response_norm,
                "overlay_legend": footer,
                "aligned_evidence": True,
                "source_size": [source_h, source_w],
                "map_size": [int(pim_map.shape[0]), int(pim_map.shape[1])],
                "crop_size": [crop_h, crop_w],
            }
        return artifacts, layout


class MockPIMExpert(PIMExpert):
    """Deterministic map-only stand-in for CPU tests."""

    def __init__(self, **kwargs):
        self.source_name = "pim_expert"
        self.evidence_name = "pim_local_anomaly"
        self.counter_explanation = PIMExpert.counter_explanation
        self.device = "cpu"
        self.weights_path = "/dev/null"
        self.repo = ""
        self.venv_site = ""
        self.results_dir = kwargs.get("results_dir") or tempfile.mkdtemp(
            prefix="pim_mock_")
        self.cache = False
        self.enabled = True
        self._model = None
        self._last_map = None
        self._timings = []

    def unavailable_reason(self) -> str:
        return "" if self.enabled else f"{self.source_name} 已停用"

    def _get_map(self, img_bgr: np.ndarray) -> np.ndarray:
        height, width = img_bgr.shape[:2]
        rows = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None]
        return np.repeat(rows, width, axis=1)
