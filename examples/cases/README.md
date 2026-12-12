# Reusable test specs (题集)

These are **synthetic example specs** for exercising the Skill across the pathway
topologies the rubric names (linear, branch, feedback loop, multi-compartment).
They are not the hidden fixed cases; run them to verify the library, e.g.

```bash
python scripts/run_case.py --spec examples/cases/linear_cascade.json --out /tmp/out --name linear --case-id demo-linear
```

| spec | covers |
|---|---|
| `linear_cascade.json` | linear signaling chain across membrane → cytoplasm → nucleus |
| `feedback_loop.json` | branch + negative feedback + complex + gene (italic) |
