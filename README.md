# Schrödinger's Filesystem (SFS)

**A filesystem could be something that uses storage, rather than something that storage contains.**

SFS is an identity-neutral research project exploring independently defined information environments, changeable physical realizations, observer-relative organization and consumer-driven integration. It is not quantum storage, a production filesystem, or a claim of general intelligence.

Think of a virtual hard drive as a portable information environment. SFS asks whether the environment can retain its identity while its supporting storage, organization and implementation change. A second question is whether different observers can see different useful organizations of the same information. A third asks how independently developed systems might discover and combine relevant information without individually prescribed connections.

## Research directions

- **Independent existence:** identity, content commitments, distributed or generative realization, adaptive capacity, continuity and recovery.
- **Organizational worlds:** versioned namespaces, contextual manifestation, alternative interpretations, isolated changes and reconciliation.
- **Consumer-driven integration:** independent producers and consumers, directed semantic bridges, non-destructive consumption and separately verified functional effects.
- **Virtual arrays (V-RAID):** compose logical information environments; physical RAID and erasure coding are optional realization strategies, not the definition of a functional domain.

None requires the others. Conventional databases, virtual storage and retrieval are important competing baselines.

## Start here

- [Architecture and boundaries](architecture/MODEL.md)
- [Exploratory research and prior art](research/FOUNDATIONS.md)
- [Evidence and reproducibility](research/EVIDENCE.md)
- [Reference model](sfs/model.py)

With Python 3.10+ (verified with 3.13.5), from the repository root:

    python -m unittest discover -s tests -v
    python research/overlap.py

The model is an in-memory, read-only projection and exact-byte resolution experiment. It does not mount a filesystem, authenticate principals, negotiate actual capacity, execute consumer code, or demonstrate live integration.

## Scientific posture

Preserve failed experiments, source commitments, precise scope and alternatives. Distinguish a specification, executable model, actual storage behavior and deployed system. No claim of architectural novelty or superiority is established. No external service or private ecosystem is required. Licensing for reuse or distribution remains an owner decision; no open-source license is implied by visibility.

## Bound snapshot follow-up

See [bound views and the relational baseline](research/BOUND_VIEWS.md). A second reference interface captures path, reference and digest and reads actual trusted local files. Twelve local tests pass; the relational baseline matches all 384 tested selections. No authenticated security boundary or architectural superiority is established.

    python -m research.selection_baseline

## Temporary workspace trial

See [ordinary application comparison and export lifetime](research/WORKSPACE_TRIAL.md). With GNU grep on Linux, run `python -m research.workspace_trial`. The experiment compares a temporary projected directory with direct access, including alias semantics and the limits of revoking already-delivered information.

## Portable snapshot and dependency build

The [manifest module](sfs/manifest.py) supports canonical snapshot descriptors verified against a separately trusted digest. See [Experiment 25](research/BUILD_TRIAL.md) for actual GNU Make/C builds, relocation, ordinary-copy and symlink comparisons, and a missing-dependency counterexample. Run `python -m research.build_trial` on Linux with GNU Make and a C compiler. Sixteen local unit tests pass. This remains a trusted reference interface, not a native filesystem or sandbox. See also [StoreOne source inspection](research/STOREONE.md) for a realization-layer precedent.
