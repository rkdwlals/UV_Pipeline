import os
import traceback
import trimesh
import numpy as np

from uv_detector import UVIssueDetector
from uv_fix import UVFixer

DATASET_DIR = "dataset"

# baseline -> ours 매핑
cases = {
    "baseline_r30.gltf": "ours_r30.gltf",
    "baseline_r50.gltf": "ours_r50.gltf",
    "baseline_r70.gltf": "ours_r70.gltf",
}

EPS = 1e-3
SIGMA = 1e-3
SEED = 42


def load_first_mesh(path: str):
    loaded = trimesh.load(path, force="scene")

    if isinstance(loaded, trimesh.Scene):
        if len(loaded.geometry) == 0:
            raise ValueError(f"No geometry found in {path}")
        first_key = list(loaded.geometry.keys())[0]
        mesh = loaded.geometry[first_key]
    else:
        mesh = loaded

    if not isinstance(mesh, trimesh.Trimesh):
        raise TypeError(f"Loaded object is not a Trimesh: {type(mesh)}")

    return mesh


def get_uv(mesh: trimesh.Trimesh):
    """
    trimesh에서 UV 추출
    """
    if mesh.visual is None:
        return None

    # TextureVisuals의 경우
    if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None:
        uv = np.asarray(mesh.visual.uv, dtype=np.float64)
        if uv.ndim == 2 and uv.shape[1] == 2:
            return uv

    return None


def set_uv(mesh: trimesh.Trimesh, new_uv: np.ndarray):
    """
    UV 다시 설정
    """
    if hasattr(mesh.visual, "uv") and mesh.visual.uv is not None:
        mesh.visual.uv = np.asarray(new_uv, dtype=np.float64)
    else:
        raise ValueError("Mesh has no UV field to overwrite.")


def process_case(folder: str, in_name: str, out_name: str):
    in_path = os.path.join(folder, in_name)
    out_path = os.path.join(folder, out_name)

    if not os.path.exists(in_path):
        print(f"  [SKIP] missing: {in_path}")
        return

    try:
        mesh = load_first_mesh(in_path)
    except Exception as e:
        print(f"  [ERROR] Failed to load {in_path}")
        print(f"  {e}")
        return

    uv = get_uv(mesh)
    if uv is None:
        print(f"  [SKIP] No UV found in {in_path}")
        return

    faces = np.asarray(mesh.faces, dtype=np.int64) if mesh.faces is not None else None

    detector = UVIssueDetector(eps=EPS)
    fixer = UVFixer(sigma=SIGMA, seed=SEED)

    try:
        issues = detector.detect_all(uv, faces=faces, eps=EPS)
        fixed_uv = fixer.auto_fix(uv, issues, sigma=SIGMA, seed=SEED)

        set_uv(mesh, fixed_uv)

        mesh.export(out_path)
        print(f"  [SAVED] {out_path}")

        # 디버그 json도 같이 저장
        debug = detector.make_debug(uv_before=uv, uv_after=fixed_uv, faces=faces, eps=EPS)
        debug_path = os.path.join(folder, out_name.replace(".gltf", "_debug.json"))
        detector.save_debug_json(debug, debug_path)
        print(f"  [DEBUG] {debug_path}")

    except Exception as e:
        print(f"  [ERROR] Failed to create {out_name} for {folder}")
        print(f"  {e}")
        traceback.print_exc()


def process_folder(folder: str):
    print(f"[PROCESS] {folder}")
    for in_name, out_name in cases.items():
        process_case(folder, in_name, out_name)


def main():
    if not os.path.exists(DATASET_DIR):
        print(f"[ERROR] DATASET_DIR not found: {DATASET_DIR}")
        return

    for name in os.listdir(DATASET_DIR):
        folder = os.path.join(DATASET_DIR, name)
        if os.path.isdir(folder):
            process_folder(folder)


if __name__ == "__main__":
    main()