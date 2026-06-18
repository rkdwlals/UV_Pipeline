import numpy as np
from typing import Dict, Optional, Tuple

from uv_detector import UVIssueDetector, UVDebugData


class UVFixer:
    def __init__(self, sigma: float = 1e-3, seed: int = 42):
        self.sigma = float(sigma)
        self.seed = int(seed)

    def fix_flipped(self, uv: np.ndarray) -> np.ndarray:
        # simplest: flip V axis
        return uv * np.array([1.0, -1.0], dtype=np.float64)

    def fix_overlap(self, uv: np.ndarray, sigma: Optional[float] = None, seed: Optional[int] = None) -> np.ndarray:
        if sigma is None:
            sigma = self.sigma
        if seed is None:
            seed = self.seed

        rng = np.random.default_rng(seed)
        return uv + rng.normal(loc=0.0, scale=float(sigma), size=uv.shape)

    def auto_fix(
        self,
        uv: np.ndarray,
        issues: Dict,
        sigma: Optional[float] = None,
        seed: Optional[int] = None
    ) -> np.ndarray:
        fixed = np.array(uv, dtype=np.float64, copy=True)

        if issues.get("flipped"):
            fixed = self.fix_flipped(fixed)

        if issues.get("overlap"):
            fixed = self.fix_overlap(fixed, sigma=sigma, seed=seed)

        return fixed

    def auto_fix_with_debug(
        self,
        uv: np.ndarray,
        eps: float = 1e-3,
        faces: Optional[np.ndarray] = None,
        sigma: Optional[float] = None,
        seed: Optional[int] = None,
        debug_json_path: Optional[str] = None
    ) -> Tuple[np.ndarray, UVDebugData]:
        detector = UVIssueDetector(eps=eps)
        issues = detector.detect_all(uv, faces=faces, eps=eps)

        fixed = self.auto_fix(uv, issues, sigma=sigma, seed=seed)

        debug = detector.make_debug(uv_before=uv, uv_after=fixed, faces=faces, eps=eps)

        if debug_json_path is not None:
            detector.save_debug_json(debug, debug_json_path)

        return fixed, debug