# Portable SFS workspace (experimental)

A regular-file image demonstrator with persistent volume/entity/revision identities, live and pinned worlds, local branches, explicit reconciliation, membership identities, operation ancestry and consumer-defined dependencies. The SFSH0001 binary format is unchanged from the hierarchical candidate. The SQLite comparator shares the semantic layer.

Python 3.12+ standard library; tested on Linux Python 3.13.5. Use trusted disposable regular files and new output directories only; never use physical devices or important data.

```sh
python make_demo.py sample.img --sample
python -B -m unittest discover -v
python -B consumer_scenario.py
python make_demo.py demo.img
python consumer.py demo.img merged consumer-flexible.json prepared --allow rate hours
python estimate.py prepared
```

Expected estimate: 120.00. The path-specific manifest instead rejects the same split world (exit 2, no output directory):

```sh
python consumer.py demo.img merged consumer-path-specific.json strict-output --allow rate hours
```

The sample generator verifies and extracts the exact compressed original sample required by two inherited CLI tests. Do not regenerate over an existing file.

Earlier runnable scenarios: `scenario.py`, `membership_scenario.py`, `coherence_scenario.py`. The historical path-only branch receipt records a former defect, not current behavior. See the root project README for the research context and scope.

## Evidence and limits

The source candidate passed 39 local tests (34 inherited); the consumer scenario reproduced identical results on SFS and SQLite. An independent explicit path-to-role copy of exported files matched the estimate. This is not a full independent semantic implementation or an equivalent durability/retention comparison. A deliberately false but validly labeled hours value passes syntax, unit and digest checks and produces 12000.00: successful consumption is not truth. Shared catalog damage can make the workspace unavailable while both structural roots remain valid. Exact retained-root historical inspection is read-only, not automatic authority recovery.

Single trusted writer, caller-supplied scope, trusted paths, whole catalog updates, unbounded published history, explicit dependency manifests, one direct tag bridge per target. No authenticated access control, live mounts, concurrent CAS, physical power-loss qualification, Windows runtime qualification, generic semantic inference, automatic consumption, or production use. No unique native storage superiority established.
