# Interaction wording → arrow semantics

The same arrow must never mean two different things. Map the material's verb to
a relation `type`, which the library renders as a distinct endpoint + line style.

| relation type | rendered endpoint | line | example wording to match |
|---|---|---|---|
| activation | → (arrowhead) | solid | promotes, activates, stimulates, induces, drives, upregulates |
| inhibition | ⊣ (T-bar) | solid | inhibits, suppresses, blocks, represses, downregulates, antagonizes |
| phosphorylation | →● (mod circle) | solid | phosphorylates, adds phosphate (P) |
| dephosphorylation | →● (mod circle) | solid | dephosphorylates, removes phosphate (-P) |
| ubiquitination | →● (mod circle) | solid | ubiquitinates, adds ubiquitin (Ub) |
| methylation | →● (mod circle) | solid | methylates |
| acetylation | →● (mod circle) | solid | acetylates |
| binding | — (no head) | solid | binds, interacts with, associates, forms a complex with |
| recruitment | → (arrowhead) | dashed | recruits, localizes X to Y |
| transport | → (arrowhead) | dashed | translocates, imports into, exports, shuttles, enters the nucleus |
| transcription | → (arrowhead) | solid | transcribes, drives transcription of |
| translation | → (arrowhead) | solid | translates, drives translation of |
| degradation | → (arrowhead) | solid | degrades, promotes degradation of |
| cleavage | → (arrowhead) | solid | cleaves, proteolytically processes |
| unknown | → (arrowhead) | dashed | any stated link whose direction/type is not given |

## Rules

1. **Direction** is a first-class field. "A activates B" = `from A, to B,
   direction forward`. "B is activated by A" = same edge, still `A -> B`. A
   feedback loop is `direction: "backward"` or `"bidirectional"`; draw it so it
   visibly returns.
2. **Evidence strength** is recorded, not guessed. `evidence: "direct"` when the
   material states the interaction; `"inferred"` when you connect two nodes the
   material mentions but does not link; `"uncertain"` when the material hedges
   ("may", "suggested", "possibly"). Inferred/uncertain edges render dashed.
3. **Modification is not activation.** "Phosphorylates X" is a *modification*
   (→●P), not a generic activation, unless the source also says the
   phosphorylation activates/inhibits X — then state both: one mod edge plus one
   activation/inhibition edge, each with its own source.
4. **Binding is symmetric by default.** "A and B interact" has no arrowhead
   (`binding`), or mark `bidirectional` if the source says so.
5. **Never reuse one arrow for an unstated chain.** If the source only says
   "A and B are both downstream of X", draw X→A and X→B as two edges only if the
   source says so; otherwise mark them `inferred`.

## What to check

- [ ] Every edge has `type`, `direction`, and `source` (or explicit `inferred`).
- [ ] "promote/inhibit" → activation/inhibition, not a plain line.
- [ ] "phosphorylates/ubiquitinates" → modification marker, not a plain arrow.
- [ ] Transport/translocation edges are dashed and cross the correct compartment boundary.
- [ ] Uncertain links are visibly dashed / marked, not drawn as confident solid arrows.
