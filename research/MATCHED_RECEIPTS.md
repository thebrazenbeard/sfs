# Matched-receipt comparison and selective replay

Follow-up to INCIDENT_BENCHMARK.md. The original adverse comparison remains in the research record: protected SQL 2.607 ms versus SFS 3.920 ms median p95, with unequal receipt work.

The selective-replay candidate keeps the entire exact registry history commitment, but reconstructs current claims only for the requested references. The append contract prohibits changing a claim's reference; a new identity requires a new admission. The historical full-replay reader is preserved as LegacyRegistry. The indexed SQL selector in this follow-up shares the actual custody resolver, registry primitives and receipt contract. This isolates a lookup implementation difference, not an independently constructed complete SQL architecture.

Run:

    python -B -m research.matched_receipts
    python -B -m unittest discover -s tests -v

Four runs (three earlier local candidate runs, one fresh verification run), each 1,152 operations per implementation, 256 initial and 336 final revisions, 680 custody events. All three readers produced 1,032 correct successful outcomes and 120 correct non-successes per run; zero incorrect outcomes. Successful batch receipts compare equal in memory within each case, including selected claims and preceding attempt outcomes. Semantic result SHA-256 (outcomes and chosen claims, not serialized full receipts) identical in all four runs: 96109b90d180b140be5903014ff8fc757e5f1c25ac73a793bb962b5d515c2b2e.

| Run | Full replay p95 ms | Filtered SFS p95 ms | SQL p95 ms |
|---|---:|---:|---:|
| 1 | 4.576 | 3.040 | 3.235 |
| 2 | 3.724 | 2.611 | 2.706 |
| 3 | 4.040 | 2.885 | 3.221 |
| 4 | 4.132 | 2.823 | 3.112 |
| Median | 4.086 | 2.854 | 3.1665 |

The candidate's median p95 is about 30% lower than full replay and 10% lower than this matched SQL selector. Timings vary by run, share a local SQLite journal, and do not establish a general architectural advantage. All 42 reference tests passed in the fresh Linux execution. Three new differential tests, written after recovering the optimization, compare actual receipts and failure outcomes for shared aliases, integrity fallback, retirement, relocation, reference immutability and unrelated state changes. These are not claimed as red-first tests.

## Rejected shortcuts and remaining limits

An unrelated custody update still invalidates an earlier global stamp: tested deliberately. The optimization does not bypass full history hashing, change the trust boundary or grant access. It assumes valid journal history written through the trusted API, not hostile database modification. Full journal hashing remains linear; the registry lock spans local file reads. Successful receipt equality does not establish identical failure diagnostics across every possible input, distributed recovery, write semantics, authentication, or atomic physical snapshots. The reference suite is not a full Windows suite. Further scale, write, integration, crash and cache tests remain necessary. The native image and portable-workspace branches are unchanged.

Prior art includes Ventana (NSDI 2006), DataLad and iRODS. Their composition, portability and data-policy capabilities are substantive competitors. No claim that a singular existing product cannot satisfy the requirements, and no requirement to reimplement adequate existing mechanisms.
