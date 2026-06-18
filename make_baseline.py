import os
import trimesh

DATASET_DIR = "dataset"

# reduction = 제거 비율
# r30 = 30% 제거, r50 = 50% 제거, r70 = 70% 제거
reductions = {
    "r30": 0.30,
    "r50": 0.50,
    "r70": 0.70,
}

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

def process_mesh(folder: str):
    original_path = os.path.join(folder, "original.gltf")

    if not os.path.exists(original_path):
        print(f"[SKIP] original.gltf not found: {folder}")
        return

    print(f"[PROCESS] {folder}")

    try:
        mesh = load_first_mesh(original_path)
    except Exception as e:
        print(f"[ERROR] Failed to load {original_path}")
        print(f"  {e}")
        return

    if mesh.faces is None or len(mesh.faces) == 0:
        print(f"[SKIP] No faces in mesh: {original_path}")
        return

    face_count = len(mesh.faces)
    print(f"  faces={face_count}")

    for tag, reduction_ratio in reductions.items():
        try:
            # trimesh/fast-simplification 환경에서는
            # simplify_quadric_decimation()이 '제거 비율(0~1)'을 받음
            simplified = mesh.simplify_quadric_decimation(reduction_ratio)

            out_path = os.path.join(folder, f"baseline_{tag}.gltf")
            simplified.export(out_path)

            new_face_count = len(simplified.faces) if simplified.faces is not None else 0
            print(f"  [SAVED] {out_path} (faces: {new_face_count})")

        except Exception as e:
            print(f"  [ERROR] Failed to create baseline_{tag} for {folder}")
            print(f"  {e}")

def main():
    if not os.path.exists(DATASET_DIR):
        print(f"[ERROR] DATASET_DIR not found: {DATASET_DIR}")
        return

    for name in os.listdir(DATASET_DIR):
        folder = os.path.join(DATASET_DIR, name)
        if os.path.isdir(folder):
            process_mesh(folder)

if __name__ == "__main__":
    main()