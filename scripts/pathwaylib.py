"""Biological mechanism / pathway diagram library.

Turns a structured mechanism spec into:
  * an editable SVG (text kept as <text>, fonttype='none'),
  * an embedded-font PDF (fonttype=42),
  * a high-DPI PNG preview,
  * a glyph map linking every entity and relation back to its source,
  * a validation layer that checks real rendering evidence.

The single source of truth is a `spec` dict (see SKILL.md Step 1):

    {
      "diagram_type": "mechanism",
      "title": "...",
      "compartments": ["extracellular", "membrane", "cytoplasm", "nucleus"],
      "entities": [
        {"id": "egfr", "label": "EGFR", "type": "protein",
         "compartment": "membrane",
         "source": {"file": "...", "quote": "..."}}
      ],
      "relations": [
        {"id": "r1", "from": "egfr", "to": "ras", "type": "activation",
         "direction": "forward", "evidence": "direct",
         "source": {"file": "...", "quote": "..."}}
      ]
    }

Every glyph carries a `source`; where the material gives no source, mark it
explicitly ({"inferred": true, "reason": "..."}) so the figure never silently
asserts an ungrounded arrow.
"""

import json
import os
import re
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager as fm  # noqa: E402
from matplotlib.patches import (Rectangle, FancyBboxPatch, Ellipse, Circle,
                                RegularPolygon, FancyArrowPatch)  # noqa: E402

__version__ = "0.2.0"


# --------------------------------------------------------------------------- #
# Semantic tables
# --------------------------------------------------------------------------- #

ENTITY_TYPES = {
    "gene":       {"shape": "ellipse",      "fill": "#e8f0fb", "stroke": "#2c5f8a",
                   "italic": True,  "gloss": "gene (italic)"},
    "protein":    {"shape": "rounded_rect", "fill": "#fdeaea", "stroke": "#b03a2e",
                   "italic": False, "gloss": "protein"},
    "rna":        {"shape": "rect",         "fill": "#eafaf1", "stroke": "#1e8449",
                   "italic": True,  "gloss": "RNA"},
    "complex":    {"shape": "hexagon",      "fill": "#f5eef8", "stroke": "#6c3483",
                   "italic": False, "gloss": "complex"},
    "ligand":     {"shape": "circle",       "fill": "#fef9e7", "stroke": "#b7950b",
                   "italic": False, "gloss": "ligand"},
    "small_molecule": {"shape": "circle",   "fill": "#fef9e7", "stroke": "#b7950b",
                   "italic": False, "gloss": "small molecule"},
    "cell_type":  {"shape": "ellipse",      "fill": "#f4f6f7", "stroke": "#5d6d7e",
                   "italic": False, "gloss": "cell type"},
    "compartment":{"shape": "container",    "fill": "#fbfbfb", "stroke": "#95a5a6",
                   "italic": False, "gloss": "compartment"},
    "phenotype":  {"shape": "rounded_rect", "fill": "#fdf2e9", "stroke": "#a04000",
                   "italic": False, "gloss": "phenotype"},
    "receptor":   {"shape": "receptor",     "fill": "#fdeaea", "stroke": "#b03a2e",
                   "italic": False, "gloss": "receptor"},
}

RELATION_TYPES = {
    "activation":       {"endpoint": "arrow", "linestyle": "solid", "gloss": "activates"},
    "inhibition":       {"endpoint": "tbar",  "linestyle": "solid", "gloss": "inhibits"},
    "phosphorylation":  {"endpoint": "mod",   "linestyle": "solid", "gloss": "phosphorylates"},
    "dephosphorylation":{"endpoint": "mod",   "linestyle": "solid", "gloss": "dephosphorylates"},
    "ubiquitination":   {"endpoint": "mod",   "linestyle": "solid", "gloss": "ubiquitinates"},
    "methylation":      {"endpoint": "mod",   "linestyle": "solid", "gloss": "methylates"},
    "acetylation":      {"endpoint": "mod",   "linestyle": "solid", "gloss": "acetylates"},
    "binding":          {"endpoint": "none",  "linestyle": "solid", "gloss": "binds"},
    "recruitment":      {"endpoint": "arrow", "linestyle": "dashed","gloss": "recruits"},
    "transport":        {"endpoint": "arrow", "linestyle": "dashed","gloss": "translocates"},
    "transcription":    {"endpoint": "arrow", "linestyle": "solid", "gloss": "transcribes"},
    "translation":      {"endpoint": "arrow", "linestyle": "solid", "gloss": "translates"},
    "degradation":      {"endpoint": "arrow", "linestyle": "solid", "gloss": "degrades"},
    "cleavage":         {"endpoint": "arrow", "linestyle": "solid", "gloss": "cleaves"},
    "unknown":          {"endpoint": "arrow", "linestyle": "dashed","gloss": "uncertain"},
}

COMPARTMENT_ORDER = {
    "extracellular": 0, "extracellular_space": 0,
    "membrane": 1, "plasma_membrane": 1,
    "cytoplasm": 2, "cytosol": 2,
    "mitochondria": 3, "mitochondrion": 3, "er": 3, "endoplasmic_reticulum": 3,
    "nucleus": 4, "nuclear": 4,
}


# --------------------------------------------------------------------------- #
# Fonts / style / layout
# --------------------------------------------------------------------------- #

def find_cjk_font() -> Optional[str]:
    candidates = ["Microsoft YaHei", "SimHei", "PingFang SC", "Noto Sans CJK SC",
                  "Source Han Sans CN", "WenQuanYi Micro Hei", "Arial Unicode MS"]
    available = {f.name for f in fm.fontManager.ttflist}
    for name in candidates:
        if name in available:
            return name
    for f in fm.fontManager.ttflist:
        if any(k in f.name for k in ("CJK", "Hei", "Song", "YaHei")):
            return f.name
    return None


def apply_style(style: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    base = {
        "font": {"family": "sans-serif", "size": 10, "cjk": None},
        "entity": {"width": 300, "height": 60, "rx": 12},
        "line": {"width": 2.2},
        "figure": {"dpi": 300, "transparent": False},
        "legend": {"show": True},
        "save": {"svg_fonttype": "none", "pdf_fonttype": 42},
    }
    if not style:
        return base
    for k, v in style.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            base[k].update(v)
        else:
            base[k] = v
    return base


def _compartment_rank(name: str) -> int:
    key = re.sub(r"[^a-z0-9]", "_", (name or "").lower())
    for known, rank in COMPARTMENT_ORDER.items():
        if key == known or key.startswith(known):
            return rank
    return 2


def layout(spec: Dict[str, Any]) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    """Return (entity_positions, compartment_boxes) in pixel coordinates."""
    style = apply_style(spec.get("style"))
    ew, eh = style["entity"]["width"], style["entity"]["height"]
    entities = spec.get("entities") or []
    comps = spec.get("compartments") or sorted(
        {e.get("compartment", "cytoplasm") for e in entities}, key=_compartment_rank)

    by_comp: Dict[str, List[Dict[str, Any]]] = {}
    for e in entities:
        by_comp.setdefault(e.get("compartment", "cytoplasm"), []).append(e)

    gap_x = ew + 100
    gap_y = eh + 90
    boxes: Dict[str, Any] = {}
    pos: Dict[str, Any] = {}
    y = 70
    for comp in sorted(comps, key=_compartment_rank):
        members = by_comp.get(comp, [])
        n = max(1, len(members))
        bw = max(ew, n * gap_x) + 120
        bh = eh + 90 if members else 70
        boxes[comp] = {"x": 60, "y": y, "w": bw, "h": bh}
        for i, e in enumerate(members):
            if isinstance(e.get("x"), (int, float)) and isinstance(e.get("y"), (int, float)):
                pos[e["id"]] = (float(e["x"]), float(e["y"]))
            else:
                pos[e["id"]] = (60 + 90 + i * gap_x, y + 50)
        y += bh + 40
    return pos, boxes


# --------------------------------------------------------------------------- #
# Rendering
# --------------------------------------------------------------------------- #

_GLYPHS: List[Dict[str, Any]] = []


def _reset_glyphs() -> None:
    _GLYPHS.clear()


def _source_of(obj: Dict[str, Any]) -> Dict[str, Any]:
    src = dict(obj.get("source") or {})
    if obj.get("inferred"):
        src["inferred"] = True
    return src


def _edge(x1, y1, x2, y2, offset: float) -> Tuple[float, float]:
    """Point `offset` units before (x2,y2) along the (x1,y1)->(x2,y2) line."""
    dx, dy = x2 - x1, y2 - y1
    L = float(np.hypot(dx, dy)) or 1.0
    return x2 - dx / L * offset, y2 - dy / L * offset


def render_diagram(spec: Dict[str, Any], out_dir: str, base_name: str) -> Tuple[str, List[Dict[str, Any]]]:
    """Render a mechanism/pathway diagram; return (svg_path, glyphs)."""
    _reset_glyphs()
    style = apply_style(spec.get("style"))
    cjk = find_cjk_font()
    if cjk:
        plt.rcParams["font.sans-serif"] = [cjk, "DejaVu Sans"]
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["svg.fonttype"] = style["save"]["svg_fonttype"]  # keep text as <text>
    plt.rcParams["pdf.fonttype"] = style["save"]["pdf_fonttype"]  # embed TrueType
    plt.rcParams["svg.hashsalt"] = "pathway-diagram"  # deterministic SVG ids
    fs = style["font"]["size"]
    ew, eh = style["entity"]["width"], style["entity"]["height"]
    dpi = style["figure"]["dpi"]

    pos, boxes = layout(spec)
    entities = spec.get("entities") or []
    relations = spec.get("relations") or []

    diagram_right = max((b["x"] + b["w"] for b in boxes.values()), default=760)
    legend_col = 320 if (relations or entities) else 0
    width = diagram_right + 60 + legend_col
    height = max((b["y"] + b["h"] for b in boxes.values()), default=500) + 140

    fig, ax = plt.subplots(figsize=(width / dpi, height / dpi), dpi=dpi)
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)  # y down, matching reading order
    ax.set_aspect("equal")
    ax.axis("off")

    # compartments
    for comp, b in boxes.items():
        ax.add_patch(Rectangle((b["x"], b["y"]), b["w"], b["h"], fill=False,
                               edgecolor="#95a5a6", lw=1, ls=(0, (5, 4)), zorder=0))
        ax.text(b["x"] + 8, b["y"] + 16, comp, fontsize=fs - 1, color="#566573",
                ha="left", va="center")

    # relations (under entities)
    for i, r in enumerate(relations):
        frm, to = r.get("from"), r.get("to")
        if frm not in pos or to not in pos:
            continue
        x1, y1 = pos[frm]
        x2, y2 = pos[to]
        c1 = (x1 + ew / 2, y1 + eh / 2)
        c2 = (x2 + ew / 2, y2 + eh / 2)
        rt = RELATION_TYPES.get(r.get("type", "unknown"), RELATION_TYPES["unknown"])
        direction = r.get("direction", "forward")
        if direction == "backward":
            c1, c2 = c2, c1
        elif direction == "bidirectional":
            pass  # handled below
        color = r.get("color", "#333333")
        lw = style["line"]["width"]
        ls = ":" if rt["linestyle"] == "dashed" else "-"
        if r.get("evidence") in ("uncertain", "inferred"):
            ls = ":"
        endpoint = rt["endpoint"]

        ex1, ey1 = c1
        off = ew / 2 + 14 if endpoint != "none" else ew / 2 + 4
        ex2, ey2 = _edge(*c1, *c2, offset=off)

        if endpoint == "arrow":
            arrowstyle = "<|-|>" if direction == "bidirectional" else "-|>"
            ax.add_patch(FancyArrowPatch((ex1, ey1), (ex2, ey2), arrowstyle=arrowstyle,
                                         mutation_scale=16, color=color, lw=lw, ls=ls, zorder=1))
        elif endpoint == "tbar":
            arrowstyle = "<|-|>" if direction == "bidirectional" else "-["
            ax.add_patch(FancyArrowPatch((ex1, ey1), (ex2, ey2), arrowstyle=arrowstyle,
                                         mutation_scale=18, color=color, lw=lw, ls=ls, zorder=1))
        elif endpoint == "mod":
            mod_labels = {"phosphorylation": "P", "dephosphorylation": "-P",
                          "ubiquitination": "Ub", "methylation": "Me", "acetylation": "Ac"}
            ax.plot([ex1, ex2], [ey1, ey2], color=color, lw=lw, ls=ls, zorder=1)
            ax.add_patch(Circle((ex2, ey2), 12, fill=True, facecolor="white",
                                edgecolor=color, lw=1.6, zorder=2))
            mlab = r.get("label") or mod_labels.get(r.get("type", ""), "")
            ax.text(ex2, ey2 - 16, mlab, fontsize=fs - 2, color=color,
                    ha="center", va="bottom")
        else:  # binding: line only
            ax.plot([ex1, ex2], [ey1, ey2], color=color, lw=lw, ls=ls, zorder=1)

        if r.get("label") and endpoint not in ("mod",):
            mx, my = (ex1 + ex2) / 2, (ey1 + ey2) / 2 - 8
            ax.text(mx, my, r["label"], fontsize=fs - 2, color="#555555",
                    ha="center", va="bottom")

        _GLYPHS.append({"glyph_id": r.get("id") or f"relation_{i}", "kind": "relation",
                        "series": f"{frm} -> {to}", "type": r.get("type"),
                        "direction": direction, "evidence": r.get("evidence"),
                        "source": _source_of(r),
                        "encoding": {"endpoint": endpoint, "linestyle": rt["linestyle"]}})

    # entities
    for e in entities:
        if e["id"] not in pos:
            continue
        x, y = pos[e["id"]]
        t = ENTITY_TYPES.get(e.get("type", "protein"), ENTITY_TYPES["protein"])
        fill = e.get("color") or t["fill"]
        stroke = e.get("stroke") or t["stroke"]
        shape = e.get("shape") or t["shape"]
        cx, cy = x + ew / 2, y + eh / 2
        if shape == "ellipse":
            p = Ellipse((cx, cy), ew, eh, fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
        elif shape == "circle":
            p = Circle((cx, cy), 30, fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
        elif shape == "hexagon":
            p = RegularPolygon((cx, cy), 6, radius=eh / 1.2, orientation=np.pi / 2,
                               fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
        elif shape == "container":
            p = Rectangle((x, y), ew, eh, fill=False, edgecolor=stroke, lw=1.5, ls=(0, (4, 3)), zorder=3)
        elif shape == "receptor":
            p = FancyBboxPatch((x, y), ew, eh, boxstyle=f"round,pad=0,rounding_size={style['entity']['rx']}",
                               fill=True, facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
            ax.plot([cx, cx], [y, y - 24], color=stroke, lw=2.2, zorder=3)  # transmembrane stem
        else:
            boxstyle = f"round,pad=0,rounding_size={style['entity']['rx']}" if shape == "rounded_rect" else "square,pad=0"
            p = FancyBboxPatch((x, y), ew, eh, boxstyle=boxstyle, fill=True,
                               facecolor=fill, edgecolor=stroke, lw=1.5, zorder=3)
        ax.add_patch(p)
        italic = "italic" if e.get("name_style") == "gene" or t.get("italic") else "normal"
        ax.text(cx, cy, e.get("label", e["id"]), fontsize=fs, style=italic,
                ha="center", va="center", zorder=4)
        enc = e.get("encoding")
        if enc and enc.get("kind") and enc.get("value") is not None:
            ax.text(cx, y + eh + 6, str(enc.get("value")), fontsize=fs - 3, color="#333333",
                    ha="center", va="top", zorder=4)
        _GLYPHS.append({"glyph_id": e["id"], "kind": "entity", "series": e.get("label", e["id"]),
                        "type": e.get("type"), "compartment": e.get("compartment"),
                        "source": _source_of(e),
                        "encoding": {"shape": shape, "fill": fill,
                                     "name_style": e.get("name_style", "")}})

    # legend: arrow types actually used + entity shapes actually used + data encoding
    if style["legend"].get("show", True):
        _draw_legend(ax, relations, entities, diagram_right + 80, fs, spec.get("legend", {}))

    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    png_path = os.path.join(out_dir, f"{base_name}.png")
    pdf_path = os.path.join(out_dir, f"{base_name}.pdf")
    fig.savefig(svg_path, format="svg", dpi=dpi)
    fig.savefig(pdf_path, format="pdf", dpi=dpi)
    fig.savefig(png_path, format="png", dpi=dpi,
                transparent=style["figure"]["transparent"])
    plt.close(fig)
    return svg_path, list(_GLYPHS)


def _draw_legend(ax, relations, entities, x0: float, fs: int, legend_cfg: Optional[Dict[str, Any]] = None) -> None:
    legend_cfg = legend_cfg or {}
    used_rels = {}
    for r in relations:
        t = r.get("type", "unknown")
        used_rels.setdefault(t, RELATION_TYPES.get(t, RELATION_TYPES["unknown"])["gloss"])
    used_ent = {}
    for e in entities:
        t = e.get("type", "protein")
        used_ent.setdefault(t, ENTITY_TYPES.get(t, ENTITY_TYPES["protein"])["gloss"])
    y = 40
    ax.text(x0, 20, "Legend", fontsize=fs, fontweight="bold", color="#333333")
    for t, gloss in sorted(used_rels.items()):
        rt = RELATION_TYPES.get(t, RELATION_TYPES["unknown"])
        if rt["endpoint"] == "arrow":
            a = FancyArrowPatch((x0, y), (x0 + 48, y), arrowstyle="-|>", mutation_scale=12,
                                color="#333333", lw=1.5, ls=":" if rt["linestyle"] == "dashed" else "-")
        elif rt["endpoint"] == "tbar":
            a = FancyArrowPatch((x0, y), (x0 + 48, y), arrowstyle="-[", mutation_scale=14,
                                color="#333333", lw=1.5)
        elif rt["endpoint"] == "mod":
            a = FancyArrowPatch((x0, y), (x0 + 40, y), arrowstyle="-", color="#333333", lw=1.5)
            ax.add_patch(Circle((x0 + 46, y), 4.5, facecolor="white", edgecolor="#333333", lw=1.1))
        else:
            a = FancyArrowPatch((x0, y), (x0 + 48, y), arrowstyle="-", color="#333333", lw=1.5)
        ax.add_patch(a)
        ax.text(x0 + 58, y, gloss, fontsize=fs - 3, color="#333333", va="center")
        y += 42
    ax.text(x0, y + 6, "Node shapes", fontsize=fs - 1, fontweight="bold", color="#333333")
    y += 46
    for t, gloss in sorted(used_ent.items()):
        info = ENTITY_TYPES.get(t, ENTITY_TYPES["protein"])
        shape = info["shape"]
        # swatch draws the SAME shape the diagram uses, so legend == figure
        if shape == "ellipse":
            ax.add_patch(Ellipse((x0 + 9, y), 22, 14, fill=True, facecolor=info["fill"],
                                 edgecolor=info["stroke"], lw=1.2))
        elif shape == "circle":
            ax.add_patch(Circle((x0 + 9, y), 7.5, fill=True, facecolor=info["fill"],
                                edgecolor=info["stroke"], lw=1.2))
        elif shape == "hexagon":
            ax.add_patch(RegularPolygon((x0 + 9, y), 6, radius=8.5, orientation=np.pi / 2,
                                        fill=True, facecolor=info["fill"],
                                        edgecolor=info["stroke"], lw=1.2))
        elif shape == "receptor":
            ax.add_patch(FancyBboxPatch((x0, y - 7), 20, 14, boxstyle="round,pad=0,rounding_size=6",
                                        fill=True, facecolor=info["fill"],
                                        edgecolor=info["stroke"], lw=1.2))
        elif shape == "rounded_rect":
            ax.add_patch(FancyBboxPatch((x0, y - 7), 18, 14, boxstyle="round,pad=0,rounding_size=4",
                                        fill=True, facecolor=info["fill"],
                                        edgecolor=info["stroke"], lw=1.2))
        else:  # rect / container / unknown
            ax.add_patch(Rectangle((x0, y - 7), 18, 14, fill=True, facecolor=info["fill"],
                                   edgecolor=info["stroke"], lw=1.2))
        ax.text(x0 + 24, y, gloss, fontsize=fs - 4, color="#333333", va="center")
        y += 34

    data_enc = legend_cfg.get("data_encoding") or []
    if data_enc:
        ax.text(x0, y + 8, "Data encoding", fontsize=fs - 1, fontweight="bold", color="#333333")
        y += 46
        for line in data_enc:
            ax.text(x0, y, str(line), fontsize=fs - 4, color="#333333", va="center")
            y += 30


# --------------------------------------------------------------------------- #
# Chart fallback
# --------------------------------------------------------------------------- #

def load_table(path: str, sheet: Optional[str] = None) -> List[Dict[str, Any]]:
    import csv
    ext = os.path.splitext(path)[1].lower()
    if ext == ".json":
        data = json.load(open(path, encoding="utf-8"))
        return data if isinstance(data, list) else data.get("rows", [])
    if ext in (".xlsx", ".xlsm", ".xls"):
        # lazy imports so CSV-only environments still work
        try:
            import openpyxl  # type: ignore
            wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
            ws = wb[sheet] if sheet else wb.worksheets[0]
            rows = list(ws.iter_rows(values_only=True))
            if not rows:
                return []
            headers = [str(h) if h is not None else "" for h in rows[0]]
            return [dict(zip(headers, [v for v in r])) for r in rows[1:]]
        except ImportError:
            try:
                import pandas as pd  # type: ignore
                df = pd.read_excel(path, sheet_name=sheet or 0)
                return df.to_dict("records")
            except ImportError:
                raise RuntimeError(
                    "reading .xlsx needs openpyxl or pandas; install one or "
                    "transcribe the table to CSV and point data.path at it")
    delim = "\t" if ext in (".tsv", ".txt") else ","
    with open(path, newline="", encoding="utf-8-sig") as fh:
        return [dict(r) for r in csv.DictReader(fh, delimiter=delim)]


def render_bar_chart(spec: Dict[str, Any], out_dir: str, base_name: str) -> Tuple[str, List[Dict[str, Any]], List[float]]:
    _reset_glyphs()
    cjk = find_cjk_font()
    if cjk:
        plt.rcParams["font.sans-serif"] = [cjk, "DejaVu Sans"]
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["pdf.fonttype"] = 42
    table = load_table(spec["data"]["path"], spec["data"].get("sheet"))
    xcol = spec.get("x", {}).get("column")
    ycol = spec.get("y", {}).get("column")
    if not xcol or not ycol:
        raise ValueError("bar chart spec needs x.column and y.column")
    labels = [str(r.get(xcol, "")) for r in table]
    values = [float(r.get(ycol, 0) or 0) for r in table]

    err = spec.get("error") or {}
    errcol = err.get("column")
    errors = [float(r.get(errcol, 0) or 0) for r in table] if errcol else None

    fig, ax = plt.subplots(figsize=tuple(spec.get("figsize", [4.5, 3.2])))
    bars = ax.bar(labels, values, yerr=errors, capsize=4, color="#4477aa",
                  error_kw={"elinewidth": 1.4})
    ax.set_xlabel((spec.get("x") or {}).get("label", xcol))
    ylabel = (spec.get("y") or {}).get("label", ycol)
    if (spec.get("y") or {}).get("unit"):
        ylabel += f" ({spec['y']['unit']})"
    ax.set_ylabel(ylabel)
    ax.set_title(spec.get("title", ""))
    fig.tight_layout()

    glyphs = [{"glyph_id": f"bar_{i}", "kind": "bar", "series": str(r.get(xcol, "")),
               "source": {"file": spec["data"]["path"], "column": ycol, "row": i, "value": values[i],
                          "error": errors[i] if errors else None,
                          "error_kind": err.get("kind") if errors else None},
               "encoding": {"x": str(r.get(xcol, "")), "height": values[i]}}
              for i, r in enumerate(table)]

    # significance brackets (each with its source), when the case gives them
    sig_specs = spec.get("significance") or []
    if sig_specs:
        bar_x = {str(lbl): float(b.get_x()) + float(b.get_width()) / 2 for lbl, b in zip(labels, bars)}
        top = max(values + (errors or [0]))
        for i, s in enumerate(sig_specs):
            between = s.get("between") or []
            if len(between) == 2 and str(between[0]) in bar_x and str(between[1]) in bar_x:
                x1, x2 = bar_x[str(between[0])], bar_x[str(between[1])]
                y0 = top + (top * 0.06 + 8) * (i + 1)
                ax.plot([x1, x1, x2, x2], [y0, y0 + 6, y0 + 6, y0], color="#333333", lw=1.2)
                ax.text((x1 + x2) / 2, y0 + 8, s.get("label", "*"), ha="center", va="bottom", fontsize=10)
                glyphs.append({"glyph_id": f"sig_{i}", "kind": "significance",
                               "series": f"{between[0]} vs {between[1]}",
                               "source": s.get("source", {}),
                               "encoding": {"between": between, "label": s.get("label", "*")}})
    bar_heights = [float(b.get_height()) for b in bars]
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    fig.savefig(svg_path, format="svg")
    fig.savefig(os.path.join(out_dir, f"{base_name}.pdf"), format="pdf")
    fig.savefig(os.path.join(out_dir, f"{base_name}.png"), dpi=300)
    plt.close(fig)
    return svg_path, glyphs, bar_heights


def render_line_chart(spec: Dict[str, Any], out_dir: str, base_name: str) -> Tuple[str, List[Dict[str, Any]], Optional[List[float]]]:
    """Line / dose-response / time-series chart with optional error bars."""
    _reset_glyphs()
    cjk = find_cjk_font()
    if cjk:
        plt.rcParams["font.sans-serif"] = [cjk, "DejaVu Sans"]
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["svg.fonttype"] = "none"
    plt.rcParams["pdf.fonttype"] = 42
    table = load_table(spec["data"]["path"], spec["data"].get("sheet"))
    xcol = spec.get("x", {}).get("column")
    ycol = spec.get("y", {}).get("column")
    if not xcol or not ycol:
        raise ValueError("line chart spec needs x.column and y.column")
    xs = [float(r.get(xcol, 0) or 0) for r in table]
    ys = [float(r.get(ycol, 0) or 0) for r in table]
    err = spec.get("error") or {}
    errcol = err.get("column")
    yerr = [float(r.get(errcol, 0) or 0) for r in table] if errcol else None

    is_scatter = (spec.get("chart_type") or "").lower() == "scatter"
    fig, ax = plt.subplots(figsize=tuple(spec.get("figsize", [4.5, 3.2])))
    ax.errorbar(xs, ys, yerr=yerr, marker="o", linestyle="none" if is_scatter else "-",
                capsize=3, color="#4477aa", markersize=5, linewidth=1.6)
    ax.set_xlabel((spec.get("x") or {}).get("label", xcol))
    ylabel = (spec.get("y") or {}).get("label", ycol)
    if (spec.get("y") or {}).get("unit"):
        ylabel += f" ({spec['y']['unit']})"
    ax.set_ylabel(ylabel)
    ax.set_title(spec.get("title", ""))
    fig.tight_layout()

    glyphs = [{"glyph_id": f"point_{i}", "kind": "point", "series": str(xs[i]),
               "source": {"file": spec["data"]["path"], "column": ycol, "row": i,
                          "x": xs[i], "value": ys[i],
                          "error": yerr[i] if yerr else None,
                          "error_kind": err.get("kind") if yerr else None},
               "encoding": {"x": xs[i], "y": ys[i]}}
              for i in range(len(table))]
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    fig.savefig(svg_path, format="svg")
    fig.savefig(os.path.join(out_dir, f"{base_name}.pdf"), format="pdf")
    fig.savefig(os.path.join(out_dir, f"{base_name}.png"), dpi=300)
    plt.close(fig)
    return svg_path, glyphs, None


# --------------------------------------------------------------------------- #
# Validation (real evidence)
# --------------------------------------------------------------------------- #

PLACEHOLDER_TOKENS = ("TODO", "PLACEHOLDER", "TBD", "XXX", "Lorem", "lorem", "{", "}")


def validate_diagram(spec: Dict[str, Any], glyphs: List[Dict[str, Any]], svg_path: str) -> List[Dict[str, str]]:
    checks: List[Dict[str, str]] = []

    def check(name: str, ok: bool, detail: str, status: Optional[str] = None) -> None:
        st = status or ("pass" if ok else "fail")
        checks.append({"name": name, "status": st, "detail": detail})

    entities = spec.get("entities") or []
    relations = spec.get("relations") or []

    check("entities_present", len(entities) > 0, f"{len(entities)} entities")
    bad_types = [e.get("id") for e in entities if e.get("type") not in ENTITY_TYPES]
    check("entity_types_valid", not bad_types, f"invalid entity types: {bad_types or 'none'}")
    check("relations_present", len(relations) > 0, f"{len(relations)} relations")
    bad_rels = [r.get("id", i) for i, r in enumerate(relations) if r.get("type") not in RELATION_TYPES]
    check("relation_types_valid", not bad_rels, f"invalid relation types: {bad_rels or 'none'}")

    # diversity guard: a figure where every node is the same type / every edge the
    # same kind is the classic "flat list of nouns, all connected alike" failure.
    if len(entities) >= 3:
        etypes = {e.get("type") for e in entities}
        if len(etypes) == 1:
            check("entity_types_distinguished", False,
                  f"all {len(entities)} entities are type '{list(etypes)[0]}'; confirm "
                  f"genes/proteins/complexes/ligands/receptors are not collapsed", status="warn")
    if len(relations) >= 3:
        rtypes = {r.get("type") for r in relations}
        if len(rtypes) == 1:
            check("relation_types_distinguished", False,
                  f"all {len(relations)} relations are '{list(rtypes)[0]}'; confirm "
                  f"activation/inhibition/modification are not collapsed", status="warn")

    no_dir = [r.get("id", i) for i, r in enumerate(relations) if not r.get("direction")]
    check("relations_have_direction", not no_dir, f"relations missing direction: {no_dir or 'none'}")
    ids = {e["id"] for e in entities}
    dangling = [r.get("from") for r in relations if r.get("from") not in ids or r.get("to") not in ids]
    check("relations_resolve_entities", not dangling, f"dangling endpoints: {dangling or 'none'}")

    no_src_e = [e.get("id") for e in entities if not (e.get("source") or e.get("inferred"))]
    no_src_r = [r.get("id", i) for i, r in enumerate(relations) if not (r.get("source") or r.get("inferred"))]
    check("entities_have_source", not no_src_e, f"entities without source: {no_src_e or 'none'}")
    check("relations_have_source", not no_src_r, f"relations without source: {no_src_r or 'none'}")

    mismatched = []
    for g in glyphs:
        if g.get("kind") != "relation":
            continue
        rt = RELATION_TYPES.get(g.get("type", "unknown"), RELATION_TYPES["unknown"])
        enc = g.get("encoding") or {}
        if enc.get("endpoint") != rt["endpoint"] or enc.get("linestyle") != rt["linestyle"]:
            mismatched.append(g["glyph_id"])
    check("arrow_matches_relation", not mismatched, f"arrow/relation mismatch: {mismatched or 'none'}")

    comps = set(spec.get("compartments") or [])
    if comps:
        stray = [e.get("id") for e in entities if e.get("compartment") not in comps]
        check("entities_in_compartment", not stray, f"entities outside declared compartments: {stray or 'none'}")

    # same name used as both gene and protein = ambiguous (needs disambiguation)
    by_name: Dict[str, set] = {}
    for e in entities:
        by_name.setdefault(str(e.get("label") or ""), set()).add(e.get("type"))
    ambig = [nm for nm, ts in by_name.items() if nm and ("gene" in ts and "protein" in ts)]
    check("gene_protein_disambiguated", not ambig,
          f"same label used as both gene and protein: {ambig or 'none'}")

    # color/size-coded entities must have a stated legend mapping (legend == figure)
    coded = [e.get("id") for e in entities if e.get("encoding") and (e.get("color") or e.get("size"))]
    legend_de = (spec.get("legend") or {}).get("data_encoding") or []
    if coded:
        check("data_encoding_declared", bool(legend_de),
              f"color/size-coded entities {coded} need a legend.data_encoding mapping")
    elif legend_de:
        check("data_encoding_declared", True, "data-encoding legend declared (no color/size-coded entity)")

    texts = [str(spec.get("title") or "")]
    texts += [str(e.get("label") or "") for e in entities]
    texts += [str(r.get("label") or "") for r in relations]
    bad = [t for t in texts if any(tok in t for tok in PLACEHOLDER_TOKENS)]
    check("no_placeholder_labels", not bad, f"placeholders: {bad or 'none'}")

    n_src = sum(1 for g in glyphs if g.get("source"))
    check("glyphs_have_source", n_src == len(glyphs) and n_src > 0,
          f"{n_src}/{len(glyphs)} glyphs carry a source")

    with open(svg_path, encoding="utf-8") as fh:
        svg = fh.read()
    n_text = svg.count("<text")
    n_shapes = svg.count("<path") + svg.count("<rect") + svg.count("<use")
    check("svg_has_text", n_text > 0, f"{n_text} <text> elements (editable)")
    check("svg_has_shapes", n_shapes > 0, f"{n_shapes} shape/path elements")
    legend_on = (spec.get("legend") or {}).get("show", True)
    if legend_on and (entities or relations):
        check("legend_present", ">Legend<" in svg,
              "legend block drawn on the figure" if ">Legend<" in svg else "legend missing from SVG")
    return checks


def verify_rendered_outputs(out_dir: str, base_name: str) -> List[Dict[str, str]]:
    checks: List[Dict[str, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    png_path = os.path.join(out_dir, f"{base_name}.png")
    if not os.path.exists(png_path):
        check("png_exists", False, "PNG missing")
    else:
        check("png_exists", True, f"{os.path.getsize(png_path)} bytes")
        try:
            arr = plt.imread(png_path)
            rgb = arr[..., :3] if arr.ndim >= 3 else arr
            frac = float((rgb.max(axis=-1) < 0.95).mean())
            check("png_not_blank", frac > 0.005, f"non-white pixel fraction {frac:.4f}")
            check("png_has_variation", float(arr.std()) > 0.01, f"pixel std {arr.std():.4f}")
        except Exception as exc:
            check("png_not_blank", False, f"cannot read PNG: {exc}")

    pdf_path = os.path.join(out_dir, f"{base_name}.pdf")
    check("pdf_exists", os.path.exists(pdf_path), "PDF present" if os.path.exists(pdf_path) else "PDF missing")
    if os.path.exists(pdf_path):
        check("pdf_non_trivial", os.path.getsize(pdf_path) > 500, f"PDF size {os.path.getsize(pdf_path)} bytes")

    svg_path = os.path.join(out_dir, f"{base_name}.svg")
    check("svg_exists", os.path.exists(svg_path), "SVG present" if os.path.exists(svg_path) else "SVG missing")
    if os.path.exists(svg_path):
        with open(svg_path, encoding="utf-8") as fh:
            svg = fh.read()
        check("svg_has_text", svg.count("<text") > 0, f"{svg.count('<text')} <text> elements")
    return checks


def run_selfcheck(spec: Dict[str, Any], glyphs: List[Dict[str, Any]],
                  svg_path: str, out_dir: str, base_name: str) -> List[Dict[str, str]]:
    return validate_diagram(spec, glyphs, svg_path) + verify_rendered_outputs(out_dir, base_name)


def validate_chart(spec: Dict[str, Any], glyphs: List[Dict[str, Any]],
                   bar_heights: Optional[List[float]] = None) -> List[Dict[str, str]]:
    """Real-evidence checks for a tabular bar chart (value <-> glyph, unit, placeholders)."""
    checks: List[Dict[str, str]] = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "status": "pass" if ok else "fail", "detail": detail})

    data_glyphs = [g for g in glyphs if g.get("kind") in ("bar", "point")]
    n_val = sum(1 for g in data_glyphs if isinstance(g.get("source", {}).get("value"), (int, float)))
    check("glyphs_have_source_value", n_val == len(data_glyphs) and n_val > 0,
          f"{n_val}/{len(data_glyphs)} data glyphs carry a numeric source value")
    n_null = sum(1 for g in data_glyphs if g.get("source", {}).get("value") is None)
    check("no_null_glyphs", n_null == 0, f"{n_null} data glyphs have a null value")

    # bidirectional mapping: rendered bar heights must equal the recorded values
    if bar_heights:
        src_vals = [float(g["source"]["value"]) for g in glyphs
                    if isinstance(g.get("source", {}).get("value"), (int, float))]
        ok = (len(bar_heights) == len(src_vals)
              and all(abs(a - b) <= 1e-6 * max(1.0, abs(b)) for a, b in zip(bar_heights, src_vals)))
        check("bar_heights_match_source", ok,
              f"rendered {len(bar_heights)} bar heights vs {len(src_vals)} source values: "
              f"{'MATCH' if ok else 'MISMATCH'}")

    sig_glyphs = [g for g in glyphs if g.get("kind") == "significance"]
    if sig_glyphs:
        n_sig_src = sum(1 for g in sig_glyphs if g.get("source"))
        check("significance_has_source", n_sig_src == len(sig_glyphs),
              f"{n_sig_src}/{len(sig_glyphs)} significance marks carry a source")

    y = spec.get("y") or {}
    if y.get("unit"):
        check("y_unit_or_declared", True, f"y unit: {y.get('unit')}")
    elif y.get("dimensionless"):
        check("y_unit_or_declared", True, "y dimensionless (explicitly declared)")
    else:
        check("y_unit_or_declared", False, "y unit missing (confirm dimensionless vs omitted)")

    if spec.get("error"):
        ek = (spec.get("error") or {}).get("kind")
        check("error_kind_recorded", bool(ek),
              f"error kind: {ek or 'MISSING (error column declared but kind not stated)'}")

    texts = [str(spec.get("title") or "")]
    texts += [str((spec.get("x") or {}).get("label") or ""), str((spec.get("y") or {}).get("label") or "")]
    bad = [t for t in texts if any(tok in t for tok in PLACEHOLDER_TOKENS)]
    check("no_placeholder_labels", not bad, f"placeholders: {bad or 'none'}")
    return checks


def write_result(result: Dict[str, Any], path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)


def write_glyph_map(glyphs: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(glyphs, fh, ensure_ascii=False, indent=2)
