# Worked example: mechanism text → figure spec

This walks a short passage to the `figure_spec`, sentence by sentence. Every
extracted entity/relation carries a `source.quote`; anything not stated is marked
`inferred`, never silently drawn.

## Input passage (synthetic example)

> "Insulin binds the insulin receptor (INSR) on the plasma membrane, which
> activates PI3K. PI3K phosphorylates AKT. Activated AKT inhibits the
> transcription factor FOXO in the nucleus and also activates mTORC1, a kinase
> complex. FOXO is suggested to repress the *MYC* gene."

## Extraction table

| sentence | entities | relations | type / direction | evidence |
|---|---|---|---|---|
| "Insulin binds INSR" | Insulin (ligand), INSR (receptor) | Insulin → INSR | binding, forward | direct |
| "activates PI3K" | PI3K (protein) | INSR → PI3K | activation, forward | direct |
| "PI3K phosphorylates AKT" | AKT (protein) | PI3K → AKT | phosphorylation, forward | direct |
| "AKT inhibits FOXO" | FOXO (protein, nucleus) | AKT → FOXO | inhibition, forward | direct |
| "AKT activates mTORC1" | mTORC1 (complex) | AKT → mTORC1 | activation, forward | direct |
| "FOXO represses *MYC*" | MYC (gene, nucleus) | FOXO → MYC | inhibition, forward | **suggested → uncertain** |

Note: "represses … is suggested" is mapped to `inhibition` with
`evidence: "uncertain"` (rendered dashed), not a confident solid arrow.

## Resulting spec

```json
{
  "diagram_type": "mechanism",
  "title": "Insulin signaling (example)",
  "compartments": ["extracellular", "membrane", "cytoplasm", "nucleus"],
  "entities": [
    {"id": "insulin", "label": "Insulin", "type": "ligand", "compartment": "extracellular",
     "source": {"file": "passage", "quote": "Insulin binds the insulin receptor"}},
    {"id": "insr", "label": "INSR", "type": "receptor", "compartment": "membrane",
     "source": {"file": "passage", "quote": "insulin receptor (INSR) on the plasma membrane"}},
    {"id": "pi3k", "label": "PI3K", "type": "protein", "compartment": "cytoplasm",
     "source": {"file": "passage", "quote": "activates PI3K"}},
    {"id": "akt", "label": "AKT", "type": "protein", "compartment": "cytoplasm",
     "source": {"file": "passage", "quote": "PI3K phosphorylates AKT"}},
    {"id": "foxo", "label": "FOXO", "type": "protein", "compartment": "nucleus",
     "source": {"file": "passage", "quote": "the transcription factor FOXO in the nucleus"}},
    {"id": "mtorc1", "label": "mTORC1", "type": "complex", "compartment": "cytoplasm",
     "source": {"file": "passage", "quote": "mTORC1, a kinase complex"}},
    {"id": "myc", "label": "MYC", "type": "gene", "compartment": "nucleus", "name_style": "gene",
     "source": {"file": "passage", "quote": "repress the MYC gene"}}
  ],
  "relations": [
    {"id": "r1", "from": "insulin", "to": "insr", "type": "binding", "direction": "forward",
     "evidence": "direct", "source": {"file": "passage", "quote": "Insulin binds the insulin receptor"}},
    {"id": "r2", "from": "insr", "to": "pi3k", "type": "activation", "direction": "forward",
     "evidence": "direct", "source": {"file": "passage", "quote": "which activates PI3K"}},
    {"id": "r3", "from": "pi3k", "to": "akt", "type": "phosphorylation", "direction": "forward",
     "evidence": "direct", "source": {"file": "passage", "quote": "PI3K phosphorylates AKT"}},
    {"id": "r4", "from": "akt", "to": "foxo", "type": "inhibition", "direction": "forward",
     "evidence": "direct", "source": {"file": "passage", "quote": "AKT inhibits FOXO"}},
    {"id": "r5", "from": "akt", "to": "mtorc1", "type": "activation", "direction": "forward",
     "evidence": "direct", "source": {"file": "passage", "quote": "also activates mTORC1"}},
    {"id": "r6", "from": "foxo", "to": "myc", "type": "inhibition", "direction": "forward",
     "evidence": "uncertain", "source": {"file": "passage", "quote": "FOXO is suggested to repress the MYC gene"}}
  ]
}
```

## Traps this example avoids

- INSR is a **receptor in the membrane**, not a cytoplasmic protein.
- AKT **branches** to FOXO and mTORC1 — two edges, not one chain.
- mTORC1 is a **complex** (hexagon), not a monomer protein.
- *MYC* is a **gene** (italic), and its repression is **hedged** ("suggested") so the
  edge is `uncertain` (dashed), not a confident arrow.
- Every row has a `source.quote`; nothing is invented.
