# Biological entity naming conventions

Rule: **match the source exactly first**, then apply these conventions where the
field demands them. The figure must never silently merge a gene with its protein
or a protein with its complex.

## Gene vs protein vs RNA

| kind | spelling | example |
|---|---|---|
| human gene | UPPERCASE, *italic* | *TP53*, *EGFR*, *KRAS* |
| human protein | UPPERCASE, roman | TP53, EGFR, KRAS |
| mouse gene | first letter upper, *italic* | *Tp53*, *Egfr* |
| mouse protein | roman | Tp53, Egfr |
| RNA / mRNA | *italic*; "mRNA"/"miRNA" prefix kept | *TP53* mRNA, miR-21 |

Use `type: "gene"` + `name_style: "gene"` to render the label italic; protein is
roman by default. Do not auto-capitalize or "fix" mixed-case symbols: `Akt`,
`mTOR`, `PTEN`, `H2AX`, `NF-κB` are each a fixed convention.

## Complexes, families, and subunits

- A multi-subunit complex is `type: "complex"` (hexagon). Keep the complex name
  (e.g. "mTORC1", "AP-1") as one node; list subunits in the caption or a bracket,
  do not draw one node per subunit.
- A protein family written generically (e.g. "RAS family", "MAPKs") is a family,
  not a single protein; mark it as `protein` with the family name, and state the
  specific member in the caption if the source names one.
- Isoforms / splice variants: keep the suffix (`AKT1`, `Akt2`); do not drop it.

## Species and cell types

- Species binomial: *italic* (*Homo sapiens*, *Mus musculus*).
- Cell type / tissue: roman (HeLa, HEK293, macrophage). `type: "cell_type"`.

## Ligands, drugs, reagents

- Keep case and hyphens: EGF, TNF-α, 5-FU, DMSO, NaCl. A ligand/small molecule is
  `type: "ligand"` (circle). Include concentration when the source gives one
  ("DMSO (0.1%)").

## Synonyms and old names

- If the source uses a synonym (e.g. "p44/42 MAPK" for ERK1/2), keep the source's
  label but record the canonical name in `source.quote` or a caption note, so the
  reader can resolve it. Never silently swap the old name for a new one.

## What to check before finalizing

- [ ] Each entity string is byte-for-byte the source string (no auto-correct).
- [ ] Gene/RNA italic, protein/complex roman.
- [ ] Complexes and families are not split into false subunits.
- [ ] The same entity is written identically everywhere (node, caption, glyph map).
