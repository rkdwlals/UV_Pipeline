import os
import json
import csv


# =========================================================
# 경로 설정
# =========================================================
SUMMARY_JSON_PATH = r"C:\Users\sch\Documents\카카오톡 받은 파일\UV\UV\data\output_v2\summary.json"
OUTPUT_DIR = os.path.dirname(SUMMARY_JSON_PATH)

FLAT_CSV_PATH = os.path.join(OUTPUT_DIR, "uv_fix_summary_flat.csv")
FILE_CSV_PATH = os.path.join(OUTPUT_DIR, "uv_fix_summary_by_file.csv")
CATEGORY_CSV_PATH = os.path.join(OUTPUT_DIR, "uv_fix_summary_by_category.csv")


# =========================================================
# 유틸
# =========================================================
def safe_get(d, *keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or k not in cur:
            return default
        cur = cur[k]
    return cur


def to_int(value, default=0):
    try:
        if value is None:
            return default
        return int(value)
    except Exception:
        return default


def to_bool(value, default=False):
    try:
        return bool(value)
    except Exception:
        return default


def get_category_from_source_path(source_path):
    """
    예:
    ...\\dataset\\angel\\Untitled30.glb -> angel
    ...\\dataset\\backhelmet\\backhelmet\\Untitled.glb -> backhelmet
    """
    normalized = source_path.replace("/", os.sep).replace("\\", os.sep)
    parts = normalized.split(os.sep)

    if "dataset" in parts:
        idx = parts.index("dataset")
        if idx + 1 < len(parts):
            return parts[idx + 1]

    return "unknown"


def get_filename_no_ext(path):
    return os.path.splitext(os.path.basename(path))[0]


def compute_change(before, after):
    return after - before


def compute_reduction(before, after):
    return before - after


def compute_reduction_rate(before, after):
    if before <= 0:
        return ""
    return round((before - after) / before * 100.0, 4)


# =========================================================
# summary.json 로드
# =========================================================
with open(SUMMARY_JSON_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

if not isinstance(data, list):
    raise ValueError("summary.json 최상위 구조가 list가 아닙니다.")


# =========================================================
# 1) flat rows 생성 (가장 중요)
# =========================================================
flat_rows = []

for file_item in data:
    source_path = file_item.get("source_path", "")
    output_path = file_item.get("output_path", "")
    report_path = file_item.get("report_path", "")
    file_status = file_item.get("status", "")
    file_error = file_item.get("error", None)

    category = get_category_from_source_path(source_path)
    file_name = get_filename_no_ext(source_path)

    mesh_objects = file_item.get("mesh_objects", [])
    if not isinstance(mesh_objects, list):
        mesh_objects = []

    # mesh object가 하나도 없는 경우도 행 하나 남기기
    if len(mesh_objects) == 0:
        flat_rows.append({
            "category": category,
            "file_name": file_name,
            "source_path": source_path,
            "output_path": output_path,
            "report_path": report_path,
            "file_status": file_status,
            "mesh_object_name": "",
            "mesh_status": "",
            "before_overlap": "",
            "after_overlap": "",
            "overlap_reduction": "",
            "overlap_change": "",
            "overlap_reduction_rate_percent": "",
            "before_overlap_flag": "",
            "after_overlap_flag": "",
            "before_flipped": "",
            "after_flipped": "",
            "before_flipped_ratio": "",
            "after_flipped_ratio": "",
            "debug_overlap_before_count": "",
            "debug_overlap_after_count": "",
            "debug_vertex_count": "",
            "improved_overlap": "",
            "resolved_overlap": "",
            "flipped_fixed": "",
            "mesh_error": "",
            "file_error": file_error,
        })
        continue

    for mesh in mesh_objects:
        mesh_name = mesh.get("object_name", "")
        mesh_status = mesh.get("status", "")
        mesh_error = mesh.get("error", None)

        issues_before = mesh.get("issues_before", {}) or {}
        issues_after = mesh.get("issues_after", {}) or {}
        debug = mesh.get("debug", {}) or {}

        before_overlap = to_int(issues_before.get("overlap_count"), 0)
        after_overlap = to_int(issues_after.get("overlap_count"), 0)

        before_overlap_flag = to_bool(issues_before.get("overlap"), False)
        after_overlap_flag = to_bool(issues_after.get("overlap"), False)

        before_flipped = to_bool(issues_before.get("flipped"), False)
        after_flipped = to_bool(issues_after.get("flipped"), False)

        before_flipped_ratio = issues_before.get("flipped_ratio", "")
        after_flipped_ratio = issues_after.get("flipped_ratio", "")

        debug_before = to_int(debug.get("overlap_before_count"), before_overlap)
        debug_after = to_int(debug.get("overlap_after_count"), after_overlap)
        debug_vertex_count = to_int(debug.get("vertex_count"), 0)

        overlap_change = compute_change(before_overlap, after_overlap)
        overlap_reduction = compute_reduction(before_overlap, after_overlap)
        overlap_reduction_rate = compute_reduction_rate(before_overlap, after_overlap)

        improved_overlap = after_overlap < before_overlap
        resolved_overlap = before_overlap > 0 and after_overlap == 0
        flipped_fixed = before_flipped and (not after_flipped)

        flat_rows.append({
            "category": category,
            "file_name": file_name,
            "source_path": source_path,
            "output_path": output_path,
            "report_path": report_path,
            "file_status": file_status,
            "mesh_object_name": mesh_name,
            "mesh_status": mesh_status,
            "before_overlap": before_overlap,
            "after_overlap": after_overlap,
            "overlap_reduction": overlap_reduction,
            "overlap_change": overlap_change,
            "overlap_reduction_rate_percent": overlap_reduction_rate,
            "before_overlap_flag": before_overlap_flag,
            "after_overlap_flag": after_overlap_flag,
            "before_flipped": before_flipped,
            "after_flipped": after_flipped,
            "before_flipped_ratio": before_flipped_ratio,
            "after_flipped_ratio": after_flipped_ratio,
            "debug_overlap_before_count": debug_before,
            "debug_overlap_after_count": debug_after,
            "debug_vertex_count": debug_vertex_count,
            "improved_overlap": improved_overlap,
            "resolved_overlap": resolved_overlap,
            "flipped_fixed": flipped_fixed,
            "mesh_error": mesh_error,
            "file_error": file_error,
        })


# =========================================================
# 2) flat csv 저장
# =========================================================
flat_fieldnames = [
    "category",
    "file_name",
    "source_path",
    "output_path",
    "report_path",
    "file_status",
    "mesh_object_name",
    "mesh_status",
    "before_overlap",
    "after_overlap",
    "overlap_reduction",
    "overlap_change",
    "overlap_reduction_rate_percent",
    "before_overlap_flag",
    "after_overlap_flag",
    "before_flipped",
    "after_flipped",
    "before_flipped_ratio",
    "after_flipped_ratio",
    "debug_overlap_before_count",
    "debug_overlap_after_count",
    "debug_vertex_count",
    "improved_overlap",
    "resolved_overlap",
    "flipped_fixed",
    "mesh_error",
    "file_error",
]

with open(FLAT_CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=flat_fieldnames)
    writer.writeheader()
    writer.writerows(flat_rows)


# =========================================================
# 3) 파일 단위 집계
# =========================================================
file_agg = {}

for row in flat_rows:
    key = row["source_path"]
    if key not in file_agg:
        file_agg[key] = {
            "category": row["category"],
            "file_name": row["file_name"],
            "source_path": row["source_path"],
            "output_path": row["output_path"],
            "report_path": row["report_path"],
            "file_status": row["file_status"],
            "mesh_count": 0,
            "mesh_fixed_count": 0,
            "mesh_failed_count": 0,
            "mesh_skipped_count": 0,
            "total_before_overlap": 0,
            "total_after_overlap": 0,
            "total_overlap_reduction": 0,
            "improved_mesh_count": 0,
            "resolved_mesh_count": 0,
            "flipped_fixed_count": 0,
            "file_error": row["file_error"],
        }

    agg = file_agg[key]
    agg["mesh_count"] += 1

    mesh_status = row["mesh_status"]
    if mesh_status == "fixed":
        agg["mesh_fixed_count"] += 1
    elif mesh_status == "failed":
        agg["mesh_failed_count"] += 1
    elif mesh_status == "skipped":
        agg["mesh_skipped_count"] += 1

    before_overlap = to_int(row["before_overlap"], 0)
    after_overlap = to_int(row["after_overlap"], 0)

    agg["total_before_overlap"] += before_overlap
    agg["total_after_overlap"] += after_overlap
    agg["total_overlap_reduction"] += (before_overlap - after_overlap)

    if row["improved_overlap"] is True:
        agg["improved_mesh_count"] += 1
    if row["resolved_overlap"] is True:
        agg["resolved_mesh_count"] += 1
    if row["flipped_fixed"] is True:
        agg["flipped_fixed_count"] += 1

file_rows = []
for _, agg in file_agg.items():
    before_total = agg["total_before_overlap"]
    after_total = agg["total_after_overlap"]

    if before_total > 0:
        reduction_rate = round((before_total - after_total) / before_total * 100.0, 4)
    else:
        reduction_rate = ""

    file_rows.append({
        **agg,
        "overlap_reduction_rate_percent": reduction_rate
    })

file_fieldnames = [
    "category",
    "file_name",
    "source_path",
    "output_path",
    "report_path",
    "file_status",
    "mesh_count",
    "mesh_fixed_count",
    "mesh_failed_count",
    "mesh_skipped_count",
    "total_before_overlap",
    "total_after_overlap",
    "total_overlap_reduction",
    "overlap_reduction_rate_percent",
    "improved_mesh_count",
    "resolved_mesh_count",
    "flipped_fixed_count",
    "file_error",
]

with open(FILE_CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=file_fieldnames)
    writer.writeheader()
    writer.writerows(file_rows)


# =========================================================
# 4) 카테고리 단위 집계
# =========================================================
category_agg = {}

for row in flat_rows:
    key = row["category"]
    if key not in category_agg:
        category_agg[key] = {
            "category": row["category"],
            "file_count": set(),
            "mesh_count": 0,
            "mesh_fixed_count": 0,
            "mesh_failed_count": 0,
            "mesh_skipped_count": 0,
            "total_before_overlap": 0,
            "total_after_overlap": 0,
            "total_overlap_reduction": 0,
            "improved_mesh_count": 0,
            "resolved_mesh_count": 0,
            "flipped_fixed_count": 0,
        }

    agg = category_agg[key]
    agg["file_count"].add(row["source_path"])
    agg["mesh_count"] += 1

    mesh_status = row["mesh_status"]
    if mesh_status == "fixed":
        agg["mesh_fixed_count"] += 1
    elif mesh_status == "failed":
        agg["mesh_failed_count"] += 1
    elif mesh_status == "skipped":
        agg["mesh_skipped_count"] += 1

    before_overlap = to_int(row["before_overlap"], 0)
    after_overlap = to_int(row["after_overlap"], 0)

    agg["total_before_overlap"] += before_overlap
    agg["total_after_overlap"] += after_overlap
    agg["total_overlap_reduction"] += (before_overlap - after_overlap)

    if row["improved_overlap"] is True:
        agg["improved_mesh_count"] += 1
    if row["resolved_overlap"] is True:
        agg["resolved_mesh_count"] += 1
    if row["flipped_fixed"] is True:
        agg["flipped_fixed_count"] += 1

category_rows = []
for _, agg in category_agg.items():
    before_total = agg["total_before_overlap"]
    after_total = agg["total_after_overlap"]

    if before_total > 0:
        reduction_rate = round((before_total - after_total) / before_total * 100.0, 4)
    else:
        reduction_rate = ""

    category_rows.append({
        "category": agg["category"],
        "file_count": len(agg["file_count"]),
        "mesh_count": agg["mesh_count"],
        "mesh_fixed_count": agg["mesh_fixed_count"],
        "mesh_failed_count": agg["mesh_failed_count"],
        "mesh_skipped_count": agg["mesh_skipped_count"],
        "total_before_overlap": agg["total_before_overlap"],
        "total_after_overlap": agg["total_after_overlap"],
        "total_overlap_reduction": agg["total_overlap_reduction"],
        "overlap_reduction_rate_percent": reduction_rate,
        "improved_mesh_count": agg["improved_mesh_count"],
        "resolved_mesh_count": agg["resolved_mesh_count"],
        "flipped_fixed_count": agg["flipped_fixed_count"],
    })

category_fieldnames = [
    "category",
    "file_count",
    "mesh_count",
    "mesh_fixed_count",
    "mesh_failed_count",
    "mesh_skipped_count",
    "total_before_overlap",
    "total_after_overlap",
    "total_overlap_reduction",
    "overlap_reduction_rate_percent",
    "improved_mesh_count",
    "resolved_mesh_count",
    "flipped_fixed_count",
]

with open(CATEGORY_CSV_PATH, "w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=category_fieldnames)
    writer.writeheader()
    writer.writerows(category_rows)


# =========================================================
# 콘솔 출력
# =========================================================
print("=" * 80)
print("완료")
print("flat csv     :", FLAT_CSV_PATH)
print("file csv     :", FILE_CSV_PATH)
print("category csv :", CATEGORY_CSV_PATH)
print("flat row 수  :", len(flat_rows))
print("file row 수  :", len(file_rows))
print("category 수  :", len(category_rows))
print("=" * 80)