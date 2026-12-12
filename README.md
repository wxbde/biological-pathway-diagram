# Biological mechanism & pathway diagram Skill

A reusable Skill that turns biological mechanism/pathway material into a
**semantically correct, source-traceable, editable** figure (SVG + PDF + PNG),
plus a glyph map and an honest `result.json`.

## What it does

Reads a mechanism spec (entities with `type`/`compartment`, relations with
`type`/`direction`/`evidence`) and renders a diagram where:

- entity kind → node shape (gene=italic ellipse, protein=rounded rect,
  complex=hexagon, ligand=circle, receptor=transmembrane, …),
- interaction kind → arrow (activation →, inhibition ⊣, modification →●,
  binding —, transport dashed →),
- compartment → top-to-bottom placement (extracellular > membrane > cytoplasm > nucleus),
- legend is auto-generated from the elements actually drawn,
- every entity/relation carries a `source` quote or explicit `inferred`,
- editable SVG keeps text as `<text>`; PDF embeds fonts; PNG is 300 dpi.

## Files

| path | purpose |
|---|---|
| `SKILL.md` | instruction set the agent follows |
| `scripts/pathwaylib.py` | library: render, validate, export, glyph map |
| `scripts/run_case.py` | one-command driver (spec → figures + self-check + result.json) |
| `references/entity-naming.md` | gene/protein/species/complex naming |
| `references/interaction-semantics.md` | wording → arrow type |
| `references/compartment-layout.md` | compartment/topology rules |
| `references/legend-coding.md` | legend/data encoding rules |
| `references/extraction-example.md` | worked text→spec extraction |
| `schemas/result.schema.md` | `result.json` contract |
| `checklists/verification.md` | annotation checklist + negative controls |
| `templates/style_default.json` | reusable style configuration |
| `templates/rubric16.json` | 16-point self-check rubric mapped to machine checks |
| `examples/README.md` | minimal synthetic example |
| `examples/cases/` | reusable test specs (linear cascade, branch + feedback) |
| `RUBRIC_MAPPING.md` | scoring point → implementation → check → evidence |

## Dependencies

- Python 3.8+, `numpy`, `matplotlib`. No pandas required (CSV/TSV/JSON read with
  the standard library; only tabular charts are supported, not `.xlsx`).
- CJK labels work when a CJK font (Microsoft YaHei / Noto Sans CJK / …) is
  installed; `find_cjk_font()` falls back gracefully.

## Invocation

```bash
python scripts/run_case.py --spec spec.json --out /app/output --name figure1 --case-id CASE
```

## Provenance and limits

- **Scope**: mechanism/pathway/flow diagrams from text + simple tabular bar
  charts. Statistical analysis, experiment design, and paper writing are out of
  scope (adjacent challenges).
- **Semantic judgement stays with the LLM/author**: the library encodes the
  shape/arrow/compartment grammar and checks consistency, but the extraction of
  entities and relations from the material is the agent's job (guided by
  `references/*`).
- **The three fixed cases are hidden** (injected at evaluation). Local checks use
  synthetic examples; they are marked as examples and never sold as case results.
- **No prepared answers**: the submission is the Skill only.
