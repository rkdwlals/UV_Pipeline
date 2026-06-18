import argparse
import csv
import os
from typing import List, Tuple


def find_cases(out_dir: str, reductions: List[int], exts: Tuple[str, ...]) -> List[dict]:
    """
    Output rows:
      mesh,reduction,condition,path
    condition in {"baseline","ours"}
    """
    rows = []
    mesh_names = sorted([d for d in os.listdir(out_dir) if os.path.isdir(os.path.join(out_dir, d))])

    for mesh in mesh_names:
        mdir = os.path.join(out_dir, mesh)

        for r in reductions:
            # You can customize these patterns to your real filenames
            patterns = [
                ("baseline", f"baseline_r{r}"),
                ("ours",     f"ours_r{r}"),
            ]

            for cond, stem in patterns:
                matched = None
                for ext in exts:
                    cand = os.path.join(mdir, stem + ext)
                    if os.path.isfile(cand):
                        matched = cand
                        break

                if matched is None:
                    # skip missing case
                    continue

                rows.append({
                    "mesh": mesh,
                    "reduction": r,
                    "condition": cond,
                    "path": matched
                })

    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out_dir", required=True, help="Python pipeline output root directory")
    ap.add_argument("--csv", required=True, help="Output manifest csv path")
    ap.add_argument("--reductions", default="0,30,50,70", help="comma-separated reductions")
    ap.add_argument("--exts", default=".glb,.gltf,.obj,.fbx", help="comma-separated extensions to search")
    args = ap.parse_args()

    reductions = [int(x.strip()) for x in args.reductions.split(",") if x.strip()]
    exts = tuple([x.strip() for x in args.exts.split(",") if x.strip()])

    rows = find_cases(args.out_dir, reductions, exts)

    os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
    with open(args.csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["mesh", "reduction", "condition", "path"])
        w.writeheader()
        for r in rows:
            w.writerow(r)

    print(f"[make_manifest] wrote {len(rows)} rows -> {args.csv}")


if __name__ == "__main__":
    main()