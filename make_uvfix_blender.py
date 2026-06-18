import bpy
import os
import sys
import json
import numpy as np


# =========================
# 경로 설정
# =========================
ROOT_DIR = r"C:/Users/sch/Documents/카카오톡 받은 파일/UV/UV/data"
DATASET_DIR = os.path.join(ROOT_DIR, "dataset")

if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

print("ROOT_DIR:", ROOT_DIR)
print("DATASET_DIR:", DATASET_DIR)
print("uv_detector exists:", os.path.exists(os.path.join(ROOT_DIR, "uv_detector.py")))
print("uv_fix exists:", os.path.exists(os.path.join(ROOT_DIR, "uv_fix.py")))
print("sys.path[0]:", sys.path[0])

from uv_detector import UVIssueDetector
from uv_fix import UVFixer

# =========================
# 경로 설정
# =========================
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_DIR = os.path.join(ROOT_DIR, "dataset")

if ROOT_DIR not in sys.path:
    sys.path.append(ROOT_DIR)

from uv_detector import UVIssueDetector
from uv_fix import UVFixer

EPS = 1e-3
SIGMA = 1e-3
SEED = 42

CASES = [
    ("blend30.glb", "fix30.glb"),
    ("blend50.glb", "fix50.glb"),
    ("blend70.glb", "fix70.glb"),
]

# =========================
# Blender scene 초기화
# =========================
def clear_scene():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)

    # orphan data 정리
    for block in bpy.data.meshes:
        if block.users == 0:
            bpy.data.meshes.remove(block)
    for block in bpy.data.materials:
        if block.users == 0:
            bpy.data.materials.remove(block)
    for block in bpy.data.images:
        if block.users == 0:
            bpy.data.images.remove(block)

# =========================
# GLB import / export
# =========================
def import_glb(filepath):
    bpy.ops.import_scene.gltf(filepath=filepath)

def export_glb(filepath):
    bpy.ops.object.select_all(action='DESELECT')
    for obj in bpy.context.scene.objects:
        # scene 내 object 전부 export
        obj.select_set(True)

    bpy.ops.export_scene.gltf(
        filepath=filepath,
        export_format='GLB',
        use_selection=True,
        export_apply=True
    )

# =========================
# UV 추출 / 적용
# Blender에서는 UV가 "vertex"가 아니라 "loop(corner)" 기준
# =========================
def get_loop_uv_and_faces(mesh):
    if not mesh.uv_layers.active:
        return None, None

    uv_layer = mesh.uv_layers.active.data

    # loop UV 배열
    uv = np.array([[luv.uv.x, luv.uv.y] for luv in uv_layer], dtype=np.float64)

    # triangulated faces를 loop 인덱스 기준으로 구성
    mesh.calc_loop_triangles()
    faces = np.array([tri.loops[:] for tri in mesh.loop_triangles], dtype=np.int64)

    return uv, faces

def set_loop_uv(mesh, fixed_uv):
    uv_layer = mesh.uv_layers.active.data
    for i, luv in enumerate(uv_layer):
        luv.uv.x = float(fixed_uv[i, 0])
        luv.uv.y = float(fixed_uv[i, 1])

# =========================
# 메쉬 오브젝트 하나 처리
# =========================
def process_mesh_object(obj, debug_dir, case_name):
    if obj.type != 'MESH':
        return False

    mesh = obj.data

    uv, faces = get_loop_uv_and_faces(mesh)
    if uv is None:
        print(f"[SKIP] No UV in object: {obj.name}")
        return False

    detector = UVIssueDetector(eps=EPS)
    fixer = UVFixer(sigma=SIGMA, seed=SEED)

    issues = detector.detect_all(uv, faces=faces, eps=EPS)
    fixed_uv = fixer.auto_fix(uv, issues, sigma=SIGMA, seed=SEED)

    set_loop_uv(mesh, fixed_uv)

    debug = detector.make_debug(uv_before=uv, uv_after=fixed_uv, faces=faces, eps=EPS)
    debug_path = os.path.join(debug_dir, f"{case_name}_{obj.name}_debug.json")
    detector.save_debug_json(debug, debug_path)

    print(f"[FIXED] {obj.name}")
    print(f"[DEBUG] {debug_path}")
    return True

# =========================
# 폴더 하나 처리
# =========================
def process_case(folder, in_name, out_name):
    in_path = os.path.join(folder, in_name)
    out_path = os.path.join(folder, out_name)

    if not os.path.exists(in_path):
        print(f"[SKIP] missing: {in_path}")
        return

    print(f"[IMPORT] {in_path}")
    clear_scene()
    import_glb(in_path)

    debug_dir = folder
    case_name = os.path.splitext(out_name)[0]

    fixed_any = False
    for obj in bpy.context.scene.objects:
        ok = process_mesh_object(obj, debug_dir, case_name)
        fixed_any = fixed_any or ok

    if not fixed_any:
        print(f"[WARN] No UV-fixed mesh found in {in_path}")

    print(f"[EXPORT] {out_path}")
    export_glb(out_path)

def main():
    if not os.path.exists(DATASET_DIR):
        print(f"[ERROR] DATASET_DIR not found: {DATASET_DIR}")
        return

    for model_name in sorted(os.listdir(DATASET_DIR)):
        folder = os.path.join(DATASET_DIR, model_name)
        if not os.path.isdir(folder):
            continue

        print("=" * 80)
        print(f"[MODEL] {model_name}")

        for in_name, out_name in CASES:
            process_case(folder, in_name, out_name)

if __name__ == "__main__":
    main()