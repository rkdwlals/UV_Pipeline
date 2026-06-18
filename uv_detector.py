import json
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Tuple

import numpy as np


@dataclass
class UVDebugData:
    eps: float
    vertex_count: int
    overlap_before_count: int
    overlap_after_count: int
    overlap_indices_before: List[int]
    overlap_indices_after: List[int]
    clusters_before: List[List[int]]
    clusters_after: List[List[int]]


class UVIssueDetector:
    """
    Overlap: eps 기반으로 UV를 grid-quantize하여 동일 cell에 2개 이상 들어가면 overlap으로 판단.
    Flipped: faces가 있으면 triangle area sign 기반으로 판정. faces 없으면 covariance determinant 휴리스틱.
    """

    def __init__(self, eps: float = 1e-3):
        self.eps = float(eps)

    def _cluster_by_grid(self, uv: np.ndarray, eps: Optional[float] = None) -> List[List[int]]:
        if eps is None:
            eps = self.eps
        eps = float(eps)

        if uv.ndim != 2 or uv.shape[1] != 2:
            raise ValueError("uv must be (N,2)")

        if len(uv) == 0:
            return []

        # quantize to integer grid
        q = np.floor(uv / eps + 0.5).astype(np.int64)  # round to nearest grid
        # key -> indices
        buckets: Dict[Tuple[int, int], List[int]] = {}
        for i, (qx, qy) in enumerate(q):
            key = (int(qx), int(qy))
            buckets.setdefault(key, []).append(i)

        # clusters = only those with size >= 2
        clusters = [idxs for idxs in buckets.values() if len(idxs) >= 2]
        # stable order: by first index
        clusters.sort(key=lambda c: c[0])
        return clusters

    def detect_overlapping(self, uv: np.ndarray, eps: Optional[float] = None) -> Dict:
        clusters = self._cluster_by_grid(uv, eps=eps)
        overlap_indices = sorted({i for c in clusters for i in c})
        return {
            "overlap": len(overlap_indices) > 0,
            "overlap_indices": overlap_indices,
            "clusters": clusters,
            "overlap_count": len(overlap_indices),
        }

    def detect_flipped(self, uv: np.ndarray, faces: Optional[np.ndarray] = None) -> Dict:
        uv = np.asarray(uv, dtype=np.float64)
        if faces is not None:
            faces = np.asarray(faces, dtype=np.int64)
            if faces.ndim != 2 or faces.shape[1] != 3:
                raise ValueError("faces must be (M,3)")
            # signed area for each triangle in UV
            u0 = uv[faces[:, 0]]
            u1 = uv[faces[:, 1]]
            u2 = uv[faces[:, 2]]
            area2 = (u1[:, 0] - u0[:, 0]) * (u2[:, 1] - u0[:, 1]) - (u1[:, 1] - u0[:, 1]) * (u2[:, 0] - u0[:, 0])
            flipped_ratio = float(np.mean(area2 < 0.0)) if len(area2) > 0 else 0.0
            flipped = flipped_ratio > 0.5  # majority flipped
            return {"flipped": bool(flipped), "flipped_ratio": flipped_ratio}
        else:
            # fallback heuristic
            cov = np.cov(uv.T) if len(uv) >= 2 else np.eye(2)
            det = float(np.linalg.det(cov))
            return {"flipped": bool(det < 0.0), "flipped_ratio": float("nan")}

    def detect_all(self, uv: np.ndarray, faces: Optional[np.ndarray] = None, eps: Optional[float] = None) -> Dict:
        out = {}
        out.update(self.detect_overlapping(uv, eps=eps))
        out.update(self.detect_flipped(uv, faces=faces))
        return out

    def make_debug(self, uv_before: np.ndarray, uv_after: np.ndarray, faces: Optional[np.ndarray] = None, eps: Optional[float] = None) -> UVDebugData:
        if eps is None:
            eps = self.eps

        before = self.detect_overlapping(uv_before, eps=eps)
        after = self.detect_overlapping(uv_after, eps=eps)

        return UVDebugData(
            eps=float(eps),
            vertex_count=int(len(uv_before)),
            overlap_before_count=int(before["overlap_count"]),
            overlap_after_count=int(after["overlap_count"]),
            overlap_indices_before=list(before["overlap_indices"]),
            overlap_indices_after=list(after["overlap_indices"]),
            clusters_before=[list(c) for c in before["clusters"]],
            clusters_after=[list(c) for c in after["clusters"]],
        )

    @staticmethod
    def save_debug_json(debug: UVDebugData, out_path: str) -> None:
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(asdict(debug), f, ensure_ascii=False, indent=2)