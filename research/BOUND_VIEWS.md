# Bound views, relational alternatives, and coalition scope

Exploratory result, 2026-12-03. Scope: read-only reference model, not a deployed security boundary.

## Hostile review

The original projection API accepted a caller-supplied path map and a separately supplied catalog at read time. An old reference a@1 could be associated with a new digest and accept replacement bytes. An invented path could also read an otherwise eligible reference. Both behaviors were reproduced in the original model. They violate stronger snapshot semantics, though the initial architecture already documented the trusted-caller assumptions.

The new Snapshot.capture freezes the selected path, reference and digest together. Snapshot.read uses those commitments, checks the supplied current eligible scope, and attempts trusted local file locators. A missing locator does not delete the logical entry. A relocated valid copy can satisfy the unchanged commitment. Corrupt copies are rejected and another valid copy can be used.

The original low-level API remains available as an experimental baseline. Snapshot is not an unforgeable capability. Direct construction, hostile Python code, false supplied scope, untrusted paths, malformed descriptors, mutable provider state, concurrency, large-file resource bounds and authenticated history remain outside the demonstrated contract. No untrusted path should reach this reader; it reads entire files and is not a native filesystem adapter.

## A simpler rival survives

The fixture in selection_baseline.py compares SFS capture to a relational query across 384 combinations of consumer, incoming bridges, scope and required tags. All 384 match exactly, including an alias shared across domains. No collision cases, timings, index cost, real event delivery, semantic inference or downstream model task are measured. The SQLite tables are in memory. The result supports retaining conventional database views as a credible implementation, not replacing them by default.

## Coalition scope

Two independent consumers with different eligible sets cannot automatically share the union of both sets as a common readable workspace. Under the deliberately narrow contract that every participant must be authorized to read every shared artifact, the common set is the intersection. This does not forbid explicitly authorized mediated computations or independently approved disclosures.

For three possible references, all 64 ordered pairs of subsets were enumerated. Union and intersection differ in 56 pairs, 27 pairs have empty intersection, and the sum of excess union memberships is 96. A separate Wolfram Language enumeration agrees. This is elementary set arithmetic, not a measured access-control violation frequency.

A useful alternative to one merged workspace is a coalition of distinct views with explicit communication and purpose boundaries. A participant could contribute a permitted result without distributing its entire source view. This remains a research hypothesis: provenance, leakage, derived-output policy, verification and authorized disclosure require separate treatment.

## Reproducibility

Python 3.13.5, isolated local environment, standard library only.

    python -m unittest discover -s tests -v
    python -m research.selection_baseline

Four new tests failed against an unimplemented stub, then passed. Full regression suite: 12/12. Python compileall passed. Two baseline runs produced byte-identical JSON. Actual local file rename, missing locator, corruption, fallback and scope checks exercised using temporary synthetic files.

Exact SHA-256:
- sfs/snapshot.py: b066302df7a87e6677d10accaac2087944a559fdae9d028afe0f43047b05407c
- tests/test_snapshot.py: 96089e53c41c75fac0590b39275a333d3c5e6969ccb85f7b8ce966a2f60113ee
- research/selection_baseline.py: c438b002780c3e22f3dbb4b5e09c5ff55bad8b76aeee2d5fd93344417bb250f6
- baseline stdout: d6f707f983396851d921c8c6f76858b45a5f2802ff4e8ea420237bfc875b2f29

Wolfram Language cross-check:
    Module[{sets=Subsets[Range[3]], pairs}, pairs=Tuples[sets,2]; {Length[pairs],Count[pairs,p_/;Union@@p =!= Intersection@@p],Count[pairs,p_/;Intersection@@p=={}],Total[Length[Union@@#]-Length[Intersection@@#]& /@ pairs]}]

Result: {64, 56, 27, 96}. No independent human or model review established.

## Related mechanisms and next falsifier

Tahoe-LAFS separates immutable byte commitments from mutable slot identifiers and access capabilities: https://tahoe-lafs.readthedocs.io/en/stable/architecture.html

Datomic's database basis and immutable data support the general precedent of point-in-time values: https://docs.datomic.com/glossary.html

Named graphs connect provenance and consumer trust decisions: https://www.sciencedirect.com/science/article/pii/S1570826805000235

Nix distinguishes stored content from derivations that describe how to construct it: https://nix.dev/manual/nix/2.34/store/derivation/index.html

These precedents are not SFS dependencies or novelty evidence. Next compare a real file-oriented consumer using the projected namespace against an ordinary explicit file-list adapter, holding available information and permissions fixed. The architectural abstraction should survive by useful behavior or lower complexity, not by vocabulary.
