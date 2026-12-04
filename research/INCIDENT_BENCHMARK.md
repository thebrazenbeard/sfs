# Incident workload: paired resolution benchmark

Scope: first sustained synthetic read/compute workload, not a full native filesystem, observer engine, independent baseline architecture or production benchmark. Run from repository root on Linux:

    python -B -m research.incident_benchmark
    python -B -m unittest discover -s tests -v

64 contexts, four initial immutable revisions each (256), expanding to 336 revisions and 680 custody events. Two local directories contain physical copies; a shared indexed SQLite registry is 98,304 bytes in these runs. Release calculates calibrated sample totals, diagnosis aggregates supporting and opposing root labels, audit verifies input digests and compatibility. Six deterministic phases: nominal, primary directory rename and eight corrupted secondary calibrations, repaired locations plus sixteen incompatible new calibration revisions, 64 new note revisions repeating existing roots, eight claim retirements plus stale requests for eight contexts, and explicit re-selection of compatible calibration revisions. Underlying physical loss or network partition is not simulated by the directory rename.

The SFS path uses the current batch API; the protected SQL path independently selects current claims using indexed queries and reads files with equivalent tested digest, native identity, eligibility, size/attempt, exact stamp and denial protections. Both share the input journal, snapshot/policy contracts, and authored consumer computations. The naive negative control omits specific checks but actually reads payloads and computes outputs. Both protected paths are tested against an authored outcome oracle, including safe non-success; neither implementation defines the expected answer. Execution order rotates by case; OS caches are not independently controlled.

## Results

Three final Linux runs at exact inherited source parent 3da6e1ca77916ab8b6b29dd4dd73789763723120. All 35 reference tests passed, no skips. Initial benchmark execution failed on invalid single-component logical paths; corrected to world-qualified paths before final runs. An earlier successful measurement preceded the final summary instrumentation. Final semantic result digest (all outcomes and selected claim IDs; timings excluded) identical across three runs: 9b8bd94edf323995852e45a0f97c91e1d0d0b0fcb1e74ef1c37eb93714cd9d56.

| Per run | SFS | Protected SQL | Naive |
|---|---:|---:|---:|
| Operations | 1152 | 1152 | 1152 |
| Correct successful results | 1032 | 1032 | 656 |
| Incorrect successes | 0 | 0 | 488 |
| Incorrect outcomes including wrong failure status | 0 | 0 | 496 |
| Delivered payload bytes (successful reads before consumer checks) | 174878 | 174878 | 181214 |
| p50 ms, runs 1/2/3 | 2.454/2.512/2.471 | 1.631/1.652/1.649 | 0.267/0.266/0.273 |
| p95 ms, runs 1/2/3 | 3.628/4.045/3.920 | 2.516/2.831/2.607 | 0.552/0.596/0.545 |

All protected outcomes and selected claim IDs match. Both correctly abstain or reject 120 operations. Naive wrong outcomes by role: release 56, diagnosis 384, audit 56. By phase (nominal/churn/drift/aliases/stale/recovered): 64/80/96/96/96/64. Nominal includes one repeated root, deliberately testing deduplication even without storage faults. The naive audit still independently checks digest and thus detects eight corrupt inputs, but returns a different status from expected protected unavailability. Median SFS p95 is about 1.50x protected SQL. No correctness advantage, and slower measured read/compute path. Prefer ordinary indexed mechanisms where sufficient.

## Boundaries and next step

This is not an independent implementation of admission/history, nor a full architecture comparison. SFS additionally constructs and checks richer receipts, whereas SQL returns selected claim IDs. The timed work is therefore not perfectly equivalent. Both protected paths hash the full journal, and the fixture's SQL indexes are also present for SFS. No claim of a fair overhead ratio for equal receipt construction, metadata I/O, physical read traffic, memory, CPU, write cost, caching, scale or end-to-end maintenance. Delivered bytes exclude unsuccessful and internal reads. The shared database size is not separate storage overhead. The audit checks input integrity, not independently authenticated provenance or execution authority. Root labels and compatibility rules are authored fixture data; no DAG engine, causal independence proof, dynamic hypotheses, asynchronous projection commit, actual build compilation, or policy gate is measured. Stale requests exercise custody stamps, not asynchronous manifestation. No independent reviewer, production deployment or fault-domain qualification. The conventional baseline remains credible. Next: instrument equal receipt contracts and profile cost by phase; optimize the existing read path without relaxing exact-state semantics, then extend a single integrated workload to real application execution, projection state and provenance.
