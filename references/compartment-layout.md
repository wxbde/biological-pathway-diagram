# Pathway direction and compartment layout

The layout itself carries mechanism meaning. A receptor drawn inside the nucleus
or an upstream ligand drawn below a downstream effector states a false claim even
if every label is spelled correctly.

## Compartment rank (top → bottom)

| rank | compartment | typical contents |
|---|---|---|
| 0 | extracellular | ligands, cytokines, extracellular matrix |
| 1 | membrane / plasma membrane | receptors, channels, GPCRs, RTKs |
| 2 | cytoplasm / cytosol | kinases, G proteins, second messengers, scaffolds |
| 3 | organelles | mitochondrial proteins, ER/Golgi residents |
| 4 | nucleus | transcription factors, coactivators, chromatin |

The library orders declared compartments by this rank, so a `membrane` box sits
above `cytoplasm` above `nucleus`. Give each entity a `compartment`; the layout
then encodes the upstream→downstream hierarchy.

## Placement rules

1. **Receptors** are anchored in the membrane (`type: "receptor"`), with their
   extracellular domain facing the ligand (drawn above) and intracellular tail
   toward the cytoplasm (drawn below).
2. **Transmembrane transport / translocation** crosses exactly one compartment
   boundary. "ERK translocates to the nucleus" is a `transport` edge from a
   cytoplasm node to a nucleus node.
3. **Transcription factors** act in the nucleus. If the source shows a
   cytoplasmic kinase activating a TF, add the explicit translocation step before
   the transcription step — do not let a cytoplasmic arrow point straight at a
   nuclear target unless the source says so.
4. **Feedback loops** return visibly (a `backward`/`bidirectional` edge), ideally
   routed on the side rather than through the middle of the figure.
5. **Branches and parallel arms** spread horizontally within one compartment
   band, so "parallel" reads as parallel, not as a chain.

## Multiple cells / cell types

If the figure spans two cells (e.g. ligand-producing cell → responding cell),
use one compartment stack per cell, label each stack with its cell type, and
draw only the stated inter-cellular signal (a ligand from cell A to a receptor
on cell B) across the boundary.

## What to check

- [ ] Every entity has a `compartment` (or explicit "whole cell" scope).
- [ ] Receptors in membrane; ligands outside; TFs in nucleus.
- [ ] Transport edges cross exactly the right boundary.
- [ ] Upstream nodes are at/above downstream nodes.
- [ ] Feedback/branch edges do not disguise themselves as linear chains.
