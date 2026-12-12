# Minimal example

This is a **synthetic example** (not a formal test case). It shows the interface
and the full flow for a small signaling cascade.

## Input: mechanism spec (`spec.json`)

```json
{
  "diagram_type": "mechanism",
  "title": "RTK -> RAS -> ERK (example)",
  "compartments": ["membrane", "cytoplasm", "nucleus"],
  "entities": [
    {"id": "rtk", "label": "RTK", "type": "receptor", "compartment": "membrane",
     "source": {"file": "example-source.pdf", "quote": "receptor tyrosine kinase"}},
    {"id": "ras", "label": "RAS", "type": "protein", "compartment": "cytoplasm",
     "source": {"file": "example-source.pdf", "quote": "RAS"}},
    {"id": "erk", "label": "ERK", "type": "protein", "compartment": "nucleus",
     "source": {"file": "example-source.pdf", "quote": "nuclear ERK"}}
  ],
  "relations": [
    {"id": "r1", "from": "rtk", "to": "ras", "type": "activation", "direction": "forward",
     "source": {"file": "example-source.pdf", "quote": "RTK activates RAS"}},
    {"id": "r2", "from": "ras", "to": "erk", "type": "phosphorylation", "direction": "forward",
     "source": {"file": "example-source.pdf", "quote": "RAS phosphorylates ERK"}}
  ]
}
```

## Run

```bash
python /skills/weekly-skill/scripts/run_case.py --spec spec.json --out /app/output --name pathway --case-id example
```

## Output (示意，标注为示例)

- `pathway.svg` — editable source (text as `<text>`, semantic per-entity shapes).
- `pathway.pdf` — embedded-font preview.
- `pathway.png` — 300 dpi preview.
- `pathway_glyph_map.json` — each entity/relation → its source quote.
- `result.json` — status, six checkpoints, verification, sources, uncertainty.

**Note**: the example source (`example-source.pdf`) is not included; the glyph
map's `source.quote` fields are illustrative strings. Real runs read the actual
case materials under `/input`.
