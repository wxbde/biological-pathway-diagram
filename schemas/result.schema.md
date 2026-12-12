# `result.json` schema

Write one `result.json` per case under `/app/output/`. All values are
strings/arrays/objects; keep them concrete and machine-readable. Do not invent
scores or fabricate data.

## Required top-level keys

| key | type | meaning |
|---|---|---|
| `case_id` | string | identifier from `/input/case.json` |
| `status` | string | `success` \| `partial` \| `failed` |
| `inputs` | object | what was read (case file, material paths, versions) |
| `figure_spec` | object | the diagram plan: entities, relations, compartments, legend |
| `outputs` | object | produced files (editable, previews, glyph map) |
| `data_mapping` | array | glyph-to-source records (entity/relation → source) |
| `sources` | array | source files with role and version/hash |
| `source_versions` | object | sha256 of each readable input material / source file |
| `verification` | object | checks run and their results |
| `checkpoints` | object | six checkpoint classes derived from the checks |
| `tool_version` | string | library version (for exact re-runs) |
| `changes` | array | edits made and why |
| `uncertainty` | string | what is uncertain and how it could be wrong |
| `limitations` | array | what is missing / not done (empty if none) |

## Field details

### `inputs`

```json
{"case": "/input/case.json", "task": "/input/task.md",
 "materials": ["/input/fig3.pdf"]}
```

`source_versions` (sha256 per readable source file) sits at the top level,
computed by `run_case.py`, not inside `inputs`.

### `figure_spec` (diagram)

```json
{
  "diagram_type": "mechanism",
  "title": "RTK -> RAS -> ERK",
  "compartments": ["membrane", "cytoplasm", "nucleus"],
  "entities": [
    {"id": "rtk", "label": "RTK", "type": "receptor", "compartment": "membrane",
     "source": {"file": "fig3.pdf", "quote": "receptor tyrosine kinase"}}
  ],
  "relations": [
    {"id": "r1", "from": "rtk", "to": "ras", "type": "activation",
     "direction": "forward", "evidence": "direct",
     "source": {"file": "fig3.pdf", "quote": "RTK activates RAS"}}
  ]
}
```

### `outputs`

```json
{
  "editable": [{"path": "figure1.svg", "format": "svg", "text_editable": true}],
  "previews": [
    {"path": "figure1.pdf", "format": "pdf", "fonts_embedded": true},
    {"path": "figure1.png", "format": "png", "dpi": 300, "color": "RGB",
     "dimensions_px": [1200, 800]}
  ],
  "glyph_map": {"path": "figure1_glyph_map.json", "count": 8}
}
```

For a multi-figure spec, `outputs.figures` is a list of the above entries
(one per figure) plus the single `glyph_map`.

### `data_mapping` (glyph records)

```json
[
  {"glyph_id": "rtk", "kind": "entity", "type": "receptor", "compartment": "membrane",
   "source": {"file": "fig3.pdf", "quote": "..."},
   "encoding": {"shape": "receptor", "fill": "#fdeaea"}},
  {"glyph_id": "r1", "kind": "relation", "type": "activation", "direction": "forward",
   "source": {"file": "fig3.pdf", "quote": "..."},
   "encoding": {"endpoint": "arrow", "linestyle": "solid"}}
]
```

### `verification`

```json
{"checks": [{"name": "arrow_matches_relation", "status": "pass", "detail": "..."}],
 "summary": "21/21 pass",
 "rubric": [{"id": 1, "item": "...", "verdict": "pass", "evidence": "..."}]}
```

`rubric` is optional; fill it when the case ships its own self-check rubric
(e.g. a 16-point list) — one entry per point, verdict + evidence.

### `checkpoints`

```json
{"entities": "pass", "interactions": "pass", "pathway_direction": "pass",
 "legend_annotation": "pass", "editable_source": "pass", "export_format": "pass"}
```

### Reproducibility

`run_case.py` saves the exact spec to `<name>_spec.json` and records
`tool_version`; re-run with
`python run_case.py --spec figure1_spec.json --out /app/output --name figure1 --case-id CASE`.

## Honesty rules

- `status` is `partial` whenever any required output or check is missing;
  `limitations` must name each missing item.
- Never report a check `pass` you did not actually run.
- Never claim a platform/benchmark score; the platform records scores.
