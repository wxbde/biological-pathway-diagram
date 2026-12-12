# Legend and data encoding

The legend must equal the figure, and any visual channel that encodes data must
be stated. A reader should be able to reconstruct every number and every meaning
from the legend alone.

## What a legend must contain

1. **Arrow/edge types** actually used: activation →, inhibition ⊣, modification
   →●, binding —, transport (dashed →). The library auto-generates this from the
   relations drawn, so it can never drift from the figure.
2. **Node shapes** actually used: gene (italic ellipse), protein (rounded rect),
   complex (hexagon), ligand (circle), receptor, cell type, phenotype. Again
   auto-generated.
3. **Any data encoding**: if node color / size / border, or edge width / color,
   encodes a value (expression, significance, confidence, timepoint), the legend
   must state the mapping — e.g. "node color: log2 fold change; red = up,
   blue = down".

## Encoding conventions

| channel | what it may encode | keep consistent |
|---|---|---|
| node color | expression / activity / group | one color scale, stated range |
| node size | expression magnitude / abundance | one scale, stated |
| node shape | entity kind (gene/protein/complex) | fixed by `type` |
| edge color | evidence strength / group | one scale, stated |
| edge dash | uncertain vs confident | dashed = inferred/uncertain |
| edge endpoint | interaction kind | fixed by `type` |

If a channel encodes nothing, do not vary it meaninglessly. If a node has an
`encoding: {"kind": "expression", "value": 2.3}`, the value is shown next to the
node and its source recorded in the glyph map.

## Consistency checks

- [ ] Every legend item appears in the figure, and every distinct arrow/shape in
      the figure appears in the legend (no orphan items, no missing items).
- [ ] Each data-coded color/size has a stated mapping with units.
- [ ] A value shown on the figure is in the glyph map with its source file/quote.
- [ ] The legend text uses the same entity/relation names as the nodes/edges.

## When the source gives no legend

Generate one from the entities/relations actually drawn (the library does this),
and record in `result.json.changes` that the legend was synthesized from the
figure, not copied from the source.
