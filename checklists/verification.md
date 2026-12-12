# Mechanism diagram verification checklist

Tick every item before finalizing. The programmatic self-check
(`run_selfcheck`) covers the machine-checkable items; the rest are human/LLM
judgement items — do them honestly.

## 1. Entities (scientific objects)

- [ ] Every entity has a `type` (gene/protein/rna/complex/ligand/cell_type/compartment/receptor/phenotype).
- [ ] Gene/RNA italic, protein/complex roman; complex vs monomer not mixed.
- [ ] Species prefix / mouse-vs-human case kept exactly (no auto-correct).
- [ ] Every entity carries a `source` (file + quote) or explicit `inferred`.
- [ ] No invented entity; no missing entity that the material states.

## 2. Relations (interactions)

- [ ] Every relation has a `type`, `direction`, and `source` (or `inferred`).
- [ ] "promote/inhibit" → activation/inhibition; "phosphorylates/ubiquitinates" → modification marker.
- [ ] Binding is headless; transport/recruitment is dashed.
- [ ] Uncertain/inferred edges are dashed/marked, not confident solid arrows.
- [ ] Both endpoints resolve to declared entity ids (no dangling arrows).

## 3. Pathway direction and topology

- [ ] Receptors in membrane; ligands outside; TFs in nucleus; compartments top→bottom.
- [ ] Upstream → downstream reads top → bottom; no reversed flow.
- [ ] Branches spread horizontally; feedback loops return visibly.
- [ ] Transport edges cross exactly the right compartment boundary.

## 4. Legend and data encoding

- [ ] Legend lists every arrow type and node shape actually used (no orphans, none missing).
- [ ] Any color/size/width that encodes a value has a stated mapping with units.
- [ ] Numbers on the figure are in the glyph map with their source.

## 5. Editable source and export

- [ ] SVG delivered with text as `<text>` (editable, font replaceable).
- [ ] PDF delivered with embedded fonts; PNG at ≥300 dpi; both non-blank.
- [ ] Someone can change one label and re-export without redrawing.

## 6. Traceability and honesty

- [ ] `result.json` has case_id, status, inputs, figure_spec, outputs,
      data_mapping, sources, verification, changes, uncertainty, limitations.
- [ ] `status` is `partial` with each missing item named, if anything is absent.
- [ ] Conflicts between data and text are recorded, not silently resolved.

## Negative controls (must fail)

- An empty spec (no entities) → `entities_present` fails.
- An unknown entity type → `entity_types_valid` fails.
- A relation with a dangling endpoint → `relations_resolve_entities` fails.
- A relation without a source → `relations_have_source` fails.
- A blank PNG → `png_not_blank` fails.
- A same label used as both gene and protein → `gene_protein_disambiguated` fails.
- A rendered bar height ≠ source value → `bar_heights_match_source` fails.
- A color/size-coded node with no legend mapping → `data_encoding_declared` fails.
- A figure with legend disabled but elements present → `legend_present` fails.
- All entities the same type (flat noun list) → `entity_types_distinguished` warns.
- All relations the same kind (no activate/inhibit distinction) → `relation_types_distinguished` warns.
- A significance mark without a source → `significance_has_source` fails.
