# Current-state batch resolution (candidate)

A historical custody view is evidence, not a current authorization decision. The low-level trusted-caller resolver accepted a previously admitted claim after its retirement when supplied the old view; this was reproduced using the preceding candidate. Do not use that API as an authorization boundary.

The additive registry interface now provides a persistent locally generated registry ID, a generation and a SHA-256 commitment to the ordered event history. A caller supplies an expected stamp to resolve_batch. Within one BEGIN IMMEDIATE transaction the registry checks exact stamp equality, reconstructs only current admitted claims, and resolves all requested pinned paths. Success returns the complete payload tuple and a receipt binding the stamp and individual read receipts. An exception returns no partial batch. A distinct registry or divergent same-generation history fails the comparison. The existing historical inspection API and low-level resolver remain available for trusted research, not protected execution.

Run:

    python -B -m unittest discover -s tests -v
    python -B -m research.custody_trial
    python -B -m research.resilience_trial

Five added tests were initially run against the preceding candidate; all five errored because the new interface did not exist, not a completed assertion-based red-green cycle. The unchanged five then passed; full reference suite 35/35, no skips, Linux Python 3.13.5. Tests cover reopen, receipt binding, retirement with surviving bytes, different registry, same-generation divergent copied registry, two concurrent writers using one expected generation, batch bounds and a corrupt final dependency. Earlier custody and recovery trial outputs reproduced exactly (SHA-256 27bb646707784048d2c83191c1774c9a0fe8b96d7eab38d66ef0f51ad7111e18 and 2ae479f7a95dd8a1f66fea994e0c098db9f026198c60dfafbdda56f5e4b07be0).

A stamp is not a signature or trust anchor. The caller still supplies policy and expected current state; an attacker controlling both can select a rollback. The lock serializes cooperating SQLite writers on the same database, not all filesystem changes, separate registry copies, or actions after return. No atomic physical read snapshot, authenticated authority, persistent receipt, external action gate, power-loss recovery, adversarial database, independent hardware failure or deployment claim. Replay and hash require the full journal; the writer lock spans file I/O. The byte bound limits returned batch payload, not total I/O or peak memory. These costs require measurement before adoption.

## Benchmark direction

Compare actual operations against both a deliberately unprotected control and a competent conventional relational implementation with equal integrity, compatibility, lineage, ordering and policy obligations. Freeze fixtures, expected outputs, fault schedule and measurement protocol before comparison. Execute real build, diagnosis and audit tasks, including nominal success and recovery, not counters assigned by implementation name. Use physical file instances and actual corruption/relocation; distinguish simulated provider outage from independent hardware loss. Record incorrect outputs, justified abstention, missed valid work, bytes read/copied, metadata and CPU costs, and latency distributions with matched cache conditions. Do not claim a comparative win until a fair end-to-end trial has run.

Projection freshness must compare exact admitted context/source/rule/authority state, not merely accept increasing counters. A context-only change can be legitimate without a new source revision; an unrecognized higher epoch is not necessarily authorized. Artifact identity and immutable revision commitments remain distinct. Disjoint known ancestry does not establish causal independence. Contextual filtering must not bypass mandatory policy enforcement, and mandatory checks cannot rely entirely on correct relevance annotations. These are design obligations, not implemented projection or provenance capabilities.
