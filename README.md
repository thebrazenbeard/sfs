# Schrödinger's Filesystem (SFS)

**A filesystem could be something that uses storage, rather than something that storage contains.**

SFS is an identity-neutral research project exploring independently defined information environments, observer-relative organization, adaptive virtual storage and consumer-driven integration.

Imagine a virtual drive whose identity and organization are not tied to one disk image or machine. Different consumers could organize the same artifacts differently, and a saved workspace could be reconstructed using different physical locations. SFS investigates whether those ideas are useful together, and where existing technologies are sufficient.

## Project status

Early executable research foundation. Not a production filesystem, mounted drive, storage service, security sandbox or proof of artificial general intelligence. The name is a metaphor, not a claim about quantum storage.

| Research direction | Current scope |
| --- | --- |
| Storage-independent existence | Versioned artifact references and exact content commitments; portable snapshot descriptors and trusted local resolution |
| Organizational worlds | Read-only consumer-relative logical paths, directed domain bridges, bound snapshots |
| Consumer-driven integration | Declared tag matching and explicit selection only; autonomous semantic consumption is exploratory |
| V-RAID | Research into composable information environments; physical redundancy, distributed placement and recovery are separate concerns |

The current reference implementation uses Python's standard library. It has no required external service or private ecosystem dependency. A trusted caller supplies access scope and file locators. It does not authenticate principals, enforce filesystem confinement, guarantee durable storage, or execute arbitrary consumer code.

## Quick start

From the repository root, with Python 3.10 or later:

```sh
python -m unittest discover -s tests -v
python -m research.overlap
python -m research.selection_baseline
```

Two additional synthetic experiments require existing Linux tools:

```sh
# Requires GNU grep
python -m research.workspace_trial

# Requires GNU Make and a C compiler
python -m research.build_trial
```

No installs, credentials or cloud accounts are needed for these experiments when the prerequisites are already available. They use self-authored synthetic data and temporary directories. Do not treat the fixture staging code as a general-purpose exporter or run untrusted code through it.

## What has been demonstrated

Fresh local verification on Python 3.13.5, Linux: all 16 unit tests passed, all four research programs completed with their assertions satisfied, and Python compilation checks passed. Independent review, CI qualification and production behavior remain unestablished.

| Experiment | Observation and limitation |
| --- | --- |
| [22: Local/global compatibility](research/FOUNDATIONS.md) | Eight locally compatible configurations, four globally feasible. A SQLite join reproduces the result. |
| [23: Relational selection](research/BOUND_VIEWS.md) | All 384 selections match an ordinary SQLite query. No unique selection advantage established. |
| [24: Ordinary application](research/WORKSPACE_TRIAL.md) | GNU grep consumes temporary projected trees; direct access gives identical matches with less copying. Already exported bytes survive scope revocation. |
| [25: Portable workspace](research/BUILD_TRIAL.md) | A fresh process reconstructs saved manifests after provider relocation and compiles two C application versions. Ordinary copies match the results; live links change with their source. A missing dependency prevents a validly selected workspace from building. |

These are bounded observations, not general performance, security or architectural-superiority claims. Earlier exploratory studies are inventoried in [evidence and reproducibility](research/EVIDENCE.md); their original private records are not included.

### External custody follow-up

A bounded [external custody experiment](research/EXTERNAL_CUSTODY.md) demonstrates stable logical manifests over relocated files using the existing snapshot reader and an ordinary SQLite locator list. Fifteen assertions passed in three matching local runs; identical-byte misattribution remains undetected. This is not automatic custody tracking, authenticated identity, or distributed recovery qualification.

### Observer-relative custody resolver

The additive [custody resolver](sfs/custody.py) selects explicitly admitted local custody claims under consumer-specific policies, checks native instance and pinned bytes, and returns a bound read receipt. Ten focused Linux tests passed, including an actual distinct-device replica recovery. See [scope, architecture and limitations](research/OBSERVER_CUSTODY.md). This is a trusted-caller experiment, not a deployed provider, authenticated access system or V-RAID durability qualification.

### Persistent custody and functional recovery

The [custody registry](sfs/registry.py) journals admission, relocation and retirement independently of world manifests. [A functional recovery trial](research/FUNCTIONAL_RECOVERY.md) executes three calculations across five custody conditions. The 30 reference unit tests pass; the prior custody trial reproduces exactly. An ordinary locator baseline matches all new results. No authenticated admission, distributed durability or automatic discovery is claimed.

### Current-state batch resolution

The [current batch interface](research/CURRENT_BATCH.md) binds reads to an exact registry identity, generation and journal commitment. It rejects stale and divergent custody stamps and returns a complete batch or failure. The reference suite now passes 35 tests, including a two-writer race; prior custody and recovery receipts reproduce exactly. Trusted-caller scope only, not authenticated authorization or distributed transaction qualification.

### Paired incident workload

[Incident benchmark](research/INCIDENT_BENCHMARK.md): 256 initial revisions, 336 final, three consumer operations across six phases. Three runs each give 1,152 operations per path. Both protected paths match all expected outcomes and selected claims; the conventional indexed SQL read path is faster in this bounded test. The deliberately unprotected control produces 488 incorrect successes. Shared registry/consumer code and unequal receipt work limit the comparison; no SFS superiority claim.

### Executable counterfactual worlds

A [world laboratory](research/WORLD_LAB.md) reconstructs and compiles competing hypotheses, uses prediction disagreement to choose informative synthetic measurements, and preserves unknown hypotheses across custody disruption. Both protected resolution paths agree. This is an authored scientific-inquiry fixture, not autonomous learning or a demonstrated filesystem advantage.

### Filesystem-facing interface

A [read-only local HTTP/DAV subset](research/DRIVE_INTERFACE.md) now exposes pinned organizational worlds and verified external custody reads to ordinary clients. The reference suite passes 39 tests. A native Windows WebClient UNC probe enumerated two worlds and read two logical files sharing one physical payload, including correct file sizes after a regression fix. A subsequent Windows test temporarily mapped two separate drive letters to distinct organizational worlds, each reading the same physical source payload. A separate process verified both mappings, and both mappings were removed and checked afterward. This qualifies a bounded read-only Windows network-drive realization, not a persistent mount, native SFS disk driver, authenticated service or complete WebDAV implementation.

### Matched-receipt follow-up

[Selective replay and matched verification](research/MATCHED_RECEIPTS.md): four runs retained identical outcomes and successful receipts while reducing median p95 from 4.086 ms to 2.854 ms versus full replay (matched SQL 3.1665 ms). The reference suite has 42 passing tests. This is bounded optimization evidence, not a unique architectural advantage; full-history hashing and global stale-state rejection remain.

## Architecture and source

- [Candidate architecture and boundaries](architecture/MODEL.md)
- [Research foundations and prior art](research/FOUNDATIONS.md)
- [Projection reference model](sfs/model.py)
- [Bound snapshot and trusted local file reader](sfs/snapshot.py)
- [Canonical snapshot manifest](sfs/manifest.py)
- [Regression tests](tests/)
- [StoreOne source assessment](research/STOREONE.md) — optional storage-adapter precedent, not an integrated dependency

The manifest binds exact logical paths, artifact references and digests. It does not identify the physical provider or grant authority. Its expected digest must come from a trusted independent source. A valid namespace does not guarantee that its content is available, that its dependencies are complete, or that a consumer is allowed to execute it.

## Research principles and contributions

Preserve negative results, compare simpler alternatives, and distinguish source, test, deployment and actual behavior. Prefer interoperable existing mechanisms over unnecessary new infrastructure. Read [AGENTS.md](AGENTS.md) before making contributions; use reviewable branches and pull requests.

SFS's next practical frontier is a bounded read-only provider interface and a fair comparison with ordinary content-addressed workspace manifests. No particular backend or private application is a required dependency.

## Licensing

Licensing for reuse or distribution remains an owner decision. Public visibility does not itself grant an open-source license.
