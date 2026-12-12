---
name: biological-pathway-diagram
description: Turn biological mechanism and pathway material (paper text, pathway figures, source data) into semantically correct, source-traceable, editable SVG/PDF/PNG diagrams. Use when the task asks to draw, recreate, or edit a biological mechanism / signaling pathway / interaction diagram, map entities and their interactions (activation, inhibition, phosphorylation, ubiquitination, binding, recruitment, transport), or place entities in correct subcellular compartments with a consistent legend.
---

# Biological mechanism / pathway diagram Skill

One problem, solved end-to-end: **turn a mechanism statement into a diagram whose
every entity and every arrow is semantically correct, traceable to its source,
and editable.** A mechanism figure is a claim, not decoration: each node means a
kind of biological object (gene / protein / complex / ligand / cell type /
compartment), each edge means a kind of interaction, and its arrowhead, line
style, direction, and compartment position must match what the material says.

## Non-negotiable invariants

1. **Entity kind → shape.** A gene is not a protein; a complex is not a monomer.
   Use the `type` field and the shape table below. Never draw all nodes as
   identical boxes.
2. **Relation kind → arrow.** activation (→), inhibition (⊣), phosphorylation
   (→●P), binding (—), transport (dashed →). Every arrow has a `type` and a
   `direction`. An unknown relationship is drawn dashed and marked, never as a
   confident solid arrow.
3. **Compartment / direction.** Receptors sit in the membrane, ligands outside,
   effectors in cytoplasm, transcription factors in the nucleus. Upstream →
   downstream flows top → bottom by compartment rank.
4. **Source or explicit "inferred".** Every entity and relation carries a
   `source` (file + quote) OR `{"inferred": true, "reason": ...}`. No silent
   invented arrows.
5. **Legend = figure.** The legend is generated from the relations/entities
   actually drawn; color/line/arrow coding must match the figure.
6. **Editable + previews.** Deliver editable SVG (text as `<text>`) PLUS
   embedded-font PDF and high-DPI PNG. Someone can change one label and re-export.

## Common extraction failures (this Skill exists to prevent these)

1. **Flat noun list** — every node drawn as one kind of box. Assign each entity a
   `type` (gene/protein/complex/ligand/receptor/…); the shape must differ.
2. **Everything is "activation"** — no distinction among promote / inhibit / bind /
   modify / transport. Map wording to `RELATION_TYPES` (see
   `references/interaction-semantics.md`).
3. **Receptor in the cytoplasm, TF in the membrane** — wrong compartment. Receptors
   sit in the membrane, transcription factors end in the nucleus (see
   `references/compartment-layout.md`).
4. **Missing or drifting legend** — legend disagrees with the colors/arrows drawn.
   The library auto-generates it from the figure; declare any data encoding in
   `legend.data_encoding`.
5. **Bitmap screenshot, no editable source** — always deliver SVG (text as `<text>`)
   plus PDF and PNG.
6. **Numbers without source** — a value/annotation with no file+quote. Every glyph
   carries a `source`; mark unstated links `inferred`.

## Where files live

- Input: `/input/case.json` and `/input/task.md`; source material (PDF/CSV) is
  provided under `/input` or named by the case. Read the actual files.
- Work: `/app/work`. Output: `/app/output/result.json` + figures.
- This skill's resources are under `/skills/weekly-skill/`: `scripts/pathwaylib.py`
  (library), `scripts/run_case.py` (driver), `references/*` (semantic tables),
  `schemas/result.schema.md`, `checklists/verification.md`.
- If `/skills/weekly-skill` is missing, apply the tables and recipes inline from
  this file and write minimal matplotlib/SVG directly.

## Fast path (preferred — three steps)

1. Read `/input/case.json`, `task.md`, and the actual source material. Extract
   entities (with `type` + `compartment`) and relations (with `type` +
   `direction` + `evidence`), each with a `source` quote. Write this as
   `spec.json` (schema in Step 1).
2. Render and verify in one command:

   ```bash
   python /skills/weekly-skill/scripts/run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE
   ```

3. Read the printed verification. Any `fail` means a real defect (missing
   source, invalid type, dangling arrow, blank preview) — fix the spec and
   re-run. The exact spec is saved as `figure1_spec.json` for re-running.

This produces `figure1.svg` (editable) + `.pdf` + `.png` + `figure1_glyph_map.json`
+ `result.json` (case_id, status, six checkpoints, sources, verification, changes,
uncertainty). Fall back to the step-by-step workflow only for unusual sources.

## Workflow (step by step)

### Step 0 — Read, do not assume

Parse the actual PDF first (use the environment's `pdf-text-tool` or `pdftotext`),
then read the extracted text — do not rely on the file name or a label to infer
content. Record every mechanism statement with its location. Do not fill gaps
from background knowledge; if a link is not stated, mark it `inferred` with a
reason. See `references/extraction-example.md` for a sentence-by-sentence
text→spec walkthrough (receptor in membrane, branch vs chain, complex vs
monomer, hedged "suggested" → uncertain edge).

### Step 1 — Write the figure spec

```json
{
  "diagram_type": "mechanism",
  "title": "EGFR -> RAS -> MAPK signaling",
  "compartments": ["extracellular", "membrane", "cytoplasm", "nucleus"],
  "entities": [
    {"id": "egfr", "label": "EGFR", "type": "protein", "compartment": "membrane",
     "source": {"file": "fig3.pdf", "quote": "EGFR receptor at the membrane"}}
  ],
  "relations": [
    {"id": "r1", "from": "egfr", "to": "ras", "type": "activation", "direction": "forward",
     "evidence": "direct", "source": {"file": "fig3.pdf", "quote": "EGFR activates RAS"}}
  ]
}
```

Entity `type` ∈ {gene, protein, rna, complex, ligand, small_molecule, cell_type,
compartment, phenotype, receptor}. Relation `type` ∈ {activation, inhibition,
phosphorylation, dephosphorylation, ubiquitination, methylation, acetylation,
binding, recruitment, transport, transcription, translation, degradation,
cleavage, unknown}. `direction` ∈ {forward, backward, bidirectional}.

Optional per entity: `color`, `shape` (override), `name_style` ("gene" for
italic), `encoding` `{"kind","value"}` for a data annotation (e.g. expression).
Optional per relation: `label`, `color`, `evidence` ("direct"|"inferred"|"uncertain").

If a node color or size **encodes data** (expression / significance / timepoint),
declare the mapping in `legend.data_encoding` (a list of short strings), e.g.
`"legend": {"data_encoding": ["node color: log2 fold change (red=up, blue=down)"]}`.
The check `data_encoding_declared` fails if a color/size-coded entity has no such
mapping, and the legend renders the strings so the legend stays equal to the figure.

### Step 2 — Check the semantics before rendering

- Gene vs protein spelling: gene *italic* (e.g. *TP53*), protein roman (TP53);
  mouse gene *Tp53*. See `references/entity-naming.md`.
- Interaction wording → relation type: "promotes/activates" → activation;
  "suppresses/blocks" → inhibition; "phosphorylates" → phosphorylation;
  "binds/interacts with" → binding; "translocates/imports into" → transport.
  See `references/interaction-semantics.md`.
- Compartment rank: extracellular < membrane < cytoplasm < organelles < nucleus.
  Receptors are in the membrane; transcription factors end in the nucleus. See
  `references/compartment-layout.md`.
- Legend/data coding: if a color/width/size encodes a value, say so and keep it
  consistent. See `references/legend-coding.md`.

### Step 3 — Render with the library

```python
import sys, json
sys.path.insert(0, "/skills/weekly-skill/scripts")
import pathwaylib as fl

spec = json.load(open("spec.json", encoding="utf-8"))
svg_path, glyphs = fl.render_diagram(spec, "/app/output", "figure1")
checks = fl.run_selfcheck(spec, glyphs, svg_path, "/app/output", "figure1")
fl.write_glyph_map(glyphs, "/app/output/figure1_glyph_map.json")
```

For a data chart (when the case gives tabular source data), use
`fl.render_bar_chart(spec, out_dir, name)` with `spec.data.path` + `x.column` +
`y.column`.

### Step 4 — Export and verify (real evidence)

`render_diagram` already saves `.svg` (text as `<text>`), `.pdf` (embedded
fonts), `.png` (300 dpi). `run_selfcheck` verifies: entities/relations present
and typed, every relation has a direction and resolvable endpoints, every glyph
has a source, arrow endpoint matches relation type, entities sit inside declared
compartments, no placeholder labels, SVG has editable text, PNG is non-blank,
PDF non-trivial. Open the PNG and look at it; fix any overlap or wrong arrow.

### Step 5 — Write `result.json`

`run_case.py` writes it for you. If writing manually, include: `case_id`,
`status` (success|partial|failed), `inputs`, `figure_spec`, `outputs`,
`data_mapping` (the glyph list), `sources`, `verification` (checks + summary),
`changes`, `uncertainty`, `limitations`. A `partial` result must name every
missing item in `limitations`.

## Diagram recipe (entities + relations + compartments)

```python
spec = {
  "title": "RTK -> RAS -> ERK",
  "compartments": ["membrane", "cytoplasm", "nucleus"],
  "entities": [
    {"id": "rtk", "label": "RTK", "type": "receptor", "compartment": "membrane",
     "source": {"file": "paper.pdf", "quote": "receptor tyrosine kinase"}},
    {"id": "ras", "label": "RAS", "type": "protein", "compartment": "cytoplasm",
     "source": {"file": "paper.pdf", "quote": "RAS"}},
    {"id": "erk", "label": "ERK", "type": "protein", "compartment": "nucleus",
     "source": {"file": "paper.pdf", "quote": "nuclear ERK"}},
  ],
  "relations": [
    {"id": "r1", "from": "rtk", "to": "ras", "type": "activation", "direction": "forward",
     "source": {"file": "paper.pdf", "quote": "RTK activates RAS"}},
    {"id": "r2", "from": "ras", "to": "erk", "type": "phosphorylation", "direction": "forward",
     "source": {"file": "paper.pdf", "quote": "RAS phosphorylates ERK"}},
  ],
}
svg, glyphs = fl.render_diagram(spec, "/app/output", "pathway")
```

## Error handling

- **Missing interaction direction**: draw dashed and mark `unknown`; never guess
  an arrowhead.
- **Same-name gene vs protein**: disambiguate by `type` and `name_style`; keep
  the source's spelling. Do not "auto-correct" `Akt`, `mTOR`, `H2AX`.
- **Data contradicts text**: keep the material's numbers, record the conflict in
  `uncertainty`/`limitations`.
- **Missing CJK font**: `find_cjk_font()` falls back automatically; if none is
  found, the figure still renders with a default sans font.
- **Export fails / renderer missing**: `status` becomes `partial`; `limitations`
  must name the missing preview; the editable SVG is always delivered.
- **Overcrowded figure**: reduce the number of entities, or set explicit `x/y`
  coordinates to spread nodes; re-open the PNG to confirm readability.

## Bundled resources

- `scripts/pathwaylib.py` — `render_diagram`, `render_bar_chart`, `validate_diagram`,
  `validate_chart`, `verify_rendered_outputs`, `run_selfcheck`, `find_cjk_font`,
  `write_glyph_map`, `write_result`; import and reuse.
- `scripts/run_case.py` — one-command driver.
- `references/entity-naming.md` — gene/protein/species/complex naming.
- `references/interaction-semantics.md` — wording → arrow type mapping.
- `references/compartment-layout.md` — compartment/topology rules.
- `references/legend-coding.md` — color/line/size → data mapping rules.
- `references/extraction-example.md` — sentence-by-sentence text→spec walkthrough.
- `schemas/result.schema.md` — the `result.json` contract.
- `checklists/verification.md` — the annotation checklist.
- `templates/style_default.json` — reusable style configuration.
- `RUBRIC_MAPPING.md` — scoring point → script/rule/check/evidence.
- `README.md` — dependencies, provenance, limits.
