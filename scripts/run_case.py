#!/usr/bin/env python3
"""One-command driver for the biological mechanism/pathway diagram Skill.

Usage:
    python run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE

Reads a mechanism/pathway `spec` (or a chart spec), renders the editable SVG +
embedded-font PDF + high-DPI PNG, writes the glyph map, runs the real-evidence
self-check, and assembles `result.json`.  The exact spec is saved next to the
figure as `<name>_spec.json` so a reviewer can re-run verbatim.
"""

import argparse
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pathwaylib as fl  # noqa: E402


def _hash_file(path: str) -> str:
    """sha256 of a file, or empty string if it cannot be read."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return ""


def _collect_source_versions(spec) -> dict:
    """sha256 of every input material / source file the spec names (when readable)."""
    versions = {}
    for f in (spec.get("inputs", {}).get("materials") or []):
        if f and os.path.exists(str(f)):
            versions[str(f)] = _hash_file(str(f))
    for s in (spec.get("sources") or []):
        fp = s.get("file")
        if fp and os.path.exists(str(fp)):
            versions[str(fp)] = _hash_file(str(fp))
    return versions


def render_one(spec, out_dir, name):
    """Render one figure; return (glyphs, checks, warnings)."""
    warnings = []
    if spec.get("entities"):
        svg_path, glyphs = fl.render_diagram(spec, out_dir, name)
        checks = fl.run_selfcheck(spec, glyphs, svg_path, out_dir, name)
    elif spec.get("data"):
        ctype = (spec.get("chart_type") or spec.get("figure_type") or "bar").lower()
        if ctype in ("line", "point", "scatter"):
            svg_path, glyphs, bar_heights = fl.render_line_chart(spec, out_dir, name)
        else:
            svg_path, glyphs, bar_heights = fl.render_bar_chart(spec, out_dir, name)
        checks = fl.validate_chart(spec, glyphs, bar_heights) + fl.verify_rendered_outputs(out_dir, name)
    else:
        raise ValueError("spec needs 'entities' (diagram) or 'data' (chart)")
    if spec.get("caption"):
        warnings.append("caption is recorded in result.json, not rendered in the figure")
    return glyphs, checks, warnings


def _figure_meta(out_dir, name):
    png_path = os.path.join(out_dir, f"{name}.png")
    dims = None
    try:
        arr = fl.plt.imread(png_path)
        h, w = arr.shape[:2]
        dims = [int(w), int(h)]
    except Exception:
        dims = None
    return {
        "name": name,
        "editable": [{"path": f"{name}.svg", "format": "svg", "text_editable": True}],
        "previews": [
            {"path": f"{name}.pdf", "format": "pdf", "fonts_embedded": True},
            {"path": f"{name}.png", "format": "png", "dpi": 300, "color": "RGB",
             "dimensions_px": dims},
        ],
    }


def _collect_outputs(out_dir, names, glyphs, glyph_map_name):
    meta = [_figure_meta(out_dir, n) for n in names]
    gm = {"path": f"{glyph_map_name}_glyph_map.json", "count": len(glyphs)}
    if len(meta) == 1:
        out = meta[0]
        out.pop("name")
        out["glyph_map"] = gm
        return out
    return {"figures": meta, "glyph_map": gm}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--name", default="figure1")
    ap.add_argument("--case-id", default=None)
    args = ap.parse_args()

    spec = json.load(open(args.spec, encoding="utf-8"))
    case_id = args.case_id or spec.get("case_id") or "unknown"
    os.makedirs(args.out, exist_ok=True)

    # persist the exact spec for re-running
    spec_save = os.path.join(args.out, f"{args.name}_spec.json")
    with open(spec_save, "w", encoding="utf-8") as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=2)

    status = "success"
    limitations = list(spec.get("limitations") or [])
    all_glyphs = []
    all_checks = []
    figure_names = []

    try:
        figures = spec.get("figures") or [{"name": args.name, "spec": spec}]
        for item in figures:
            sub = item.get("spec") or item
            nm = item.get("name", args.name)
            figure_names.append(nm)
            glyphs, checks, warnings = render_one(sub, args.out, nm)
            all_glyphs.extend(glyphs)
            all_checks.extend(checks)
            limitations.extend(warnings)
    except Exception as exc:
        status = "failed"
        limitations.append(f"{type(exc).__name__}: {exc}")
        all_checks.append({"name": "run", "status": "fail", "detail": str(exc)})

    fails = [c for c in all_checks if c.get("status") == "fail"]
    if fails and status == "success":
        status = "partial"
    if fails:
        limitations.append("selfcheck fails: " + ", ".join(c["name"] for c in fails))
    warns = [c for c in all_checks if c.get("status") == "warn"]
    if warns:
        limitations.append("review: " + "; ".join(f"{c['name']}: {c['detail']}" for c in warns))

    def cstat(*names):
        rel = [c for c in all_checks if c.get("name") in names]
        if not rel:
            return "n/a"
        return "pass" if all(c.get("status") in ("pass", "warn") for c in rel) else "fail"

    checkpoints = {
        "entities": cstat("entities_present", "entity_types_valid", "entities_have_source"),
        "interactions": cstat("relations_present", "relation_types_valid", "arrow_matches_relation"),
        "pathway_direction": cstat("relations_have_direction", "relations_resolve_entities"),
        "legend_annotation": cstat("no_placeholder_labels", "glyphs_have_source",
                                   "legend_present", "data_encoding_declared"),
        "editable_source": cstat("svg_exists", "svg_has_text"),
        "export_format": cstat("png_exists", "png_not_blank", "pdf_exists", "pdf_non_trivial"),
    }

    # glyph map sidecar (one source file is `result.json` itself)
    glyph_map_path = os.path.join(args.out, f"{args.name}_glyph_map.json")
    fl.write_glyph_map(all_glyphs, glyph_map_path)

    result = {
        "case_id": case_id,
        "status": status,
        "inputs": spec.get("inputs", {}),
        "figure_spec": spec,
        "outputs": _collect_outputs(args.out, figure_names or [args.name], all_glyphs, args.name),
        "data_mapping": all_glyphs,
        "sources": spec.get("sources", []),
        "source_versions": _collect_source_versions(spec),
        "verification": {
            "checks": all_checks,
            "summary": f"{len(all_checks) - len(fails)}/{len(all_checks)} pass",
            "rubric": spec.get("rubric") or [],
        },
        "checkpoints": checkpoints,
        "tool_version": getattr(fl, "__version__", "unknown"),
        "changes": spec.get("changes", []),
        "uncertainty": spec.get("uncertainty", ""),
        "limitations": limitations,
    }
    fl.write_result(result, os.path.join(args.out, "result.json"))
    print(json.dumps({
        "status": result["status"],
        "case_id": result["case_id"],
        "outputs": result["outputs"],
        "verification": result["verification"]["summary"],
        "checkpoints": result["checkpoints"],
        "fails": [c["name"] for c in fails],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
