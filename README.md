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

## Experimental portable workspace

A separate, runnable research demonstrator is available in [research/portable_workspace](research/portable_workspace/README.md). It preserves the original reference implementation and explores regular-file images, revision-aware live/pinned worlds, explicit branching and reconciliation, persistent memberships, operation ancestry, and consumer-defined dependencies. The local demonstrator passed 39 tests; it is not a mounted filesystem or a selected production format.

```sh
cd research/portable_workspace
python make_demo.py sample.img --sample
python -B -m unittest discover -v
python make_demo.py demo.img
python consumer.py demo.img merged consumer-flexible.json prepared --allow rate hours
python estimate.py prepared
```

Expected estimate: `120.00`. A path-specific consumer rejects the same split world. SQLite and an explicit conventional path mapping match the reported application result. A falsely labeled input can still pass structural validation and yield a wrong estimate. The shared catalog remains a failure point; authority, concurrency, native OS integration and physical crash recovery are unqualified. Use only disposable regular files; never physical devices. See the demonstrator guide for limitations and reproducible scenarios.

## What has been demonstrated

Fresh local verification on Python 3.13.5, Linux: all 16 unit tests passed, all four research programs completed with their assertions satisfied, and Python compilation checks passed. Independent review, CI qualification and production behavior remain unestablished.

| Experiment | Observation and limitation |
| --- | --- |
| [22: Local/global compatibility](research/FOUNDATIONS.md) | Eight locally compatible configurations, four globally feasible. A SQLite join reproduces the result. |
| [23: Relational selection](research/BOUND_VIEWS.md) | All 384 selections match an ordinary SQLite query. No unique selection advantage established. |
| [24: Ordinary application](research/WORKSPACE_TRIAL.md) | GNU grep consumes temporary projected trees; direct access gives identical matches with less copying. Already exported bytes survive scope revocation. |
| [25: Portable workspace](research/BUILD_TRIAL.md) | A fresh process reconstructs saved manifests after provider relocation and compiles two C application versions. Ordinary copies match the results; live links change with their source. A missing dependency prevents a validly selected workspace from building. |

These are bounded observations, not general performance, security or architectural-superiority claims. Earlier exploratory studies are inventoried in [evidence and reproducibility](research/EVIDENCE.md); their original private records are not included.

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

The research frontiers are interchangeable providers and the integrated portable workspace, compared against conventional storage and explicit manifests. Native disk-format and operating-system qualification remain future milestones. No particular backend or private application is a required dependency.

## Licensing

Licensing for reuse or distribution remains an owner decision. Public visibility does not itself grant an open-source license.
