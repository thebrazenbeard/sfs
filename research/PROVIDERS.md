# Experiment 26 — Interchangeable bounded providers

## Scope and behavior

The candidate Provider protocol accepts a logical reference, expected SHA-256 and maximum byte count; it returns complete bytes or an explicit failure. LocalFiles resolves reference-keyed trusted file locators. CAS resolves a digest-named object in a trusted directory. read_verified consumes a frozen Snapshot, caller-supplied scope, ordered providers and attempt/byte budgets. It checks scope before provider access, verifies complete bytes, and tries alternatives after unavailable, size-limit or integrity failures. PermissionError stops resolution, even if another provider might succeed. All unsuccessful recoverable attempts are recorded by category in ReadFailure.outcomes; a success returns bytes, not a diagnostic trace.

Choose a per-attempt limit between zero and 64 MiB, inclusive, and a positive attempt count. The supplied local adapters read at most limit+1 bytes per attempt in chunks; hence the bound on application-level input bytes per resolver call is attempts times (limit+1). This is not a bound on OS readahead, memory overhead, provider-internal work, latency, or concurrent calls. The adapters return entire payloads in memory. Direct calls to adapters presume a validated limit; use the resolver interface. The caller supplies trusted snapshots, scope, providers, roots and stable regular-file paths. Symlinks, stat/open races, hostile providers, authenticated access, concurrent mutation, process isolation, native path confinement and distributed consistency remain unqualified. No network, installation, writes, or general arbitrary-path exporter in the provider API.

## Actual experiment

Same self-authored GNU Make/C fixture as Experiment 25; two worlds, five source files per world. An independently written ordinary manifest uses the same paths, version references, digests, scope, ordered physical alternatives and 1024-byte application-level read limit. Both methods use the same build tool and staged-copy workload. The tested failure states apply to the configuration header only; all other inputs are valid. Provider directories share one local experimental environment, not independent physical failure domains.

| Local header | CAS header | Both resolvers |
| --- | --- | --- |
| Valid | Valid | Correct build |
| Missing | Valid | Correct build |
| Same-size corruption | Valid | Correct build |
| Valid | Missing | Correct build |
| Same-size corruption | Missing | Correct rejection |

All ten cases matched, eight successful paired cases, sixteen successful builds in total per trial. Neither method built an incomplete workspace in the rejected cases. Four same-size corrupt local files passed existence/length checking but not the pinned digest. Both frozen descriptor commitments remained unchanged across all states. There is no demonstrated speed, storage or information-selection advantage over the conventional resolver. The baseline is deliberately limited to the tested missing/corrupt/valid fixture; it does not independently qualify the broader permission, budget and exception behavior.

## Reproduction

Python 3.13.5, local Linux, standard library, GNU Make and C compiler from the existing fixture environment.

    python -m unittest discover -s tests -v
    python -m research.provider_trial
    python -m compileall -q sfs research tests

Eight new tests on an unimplemented stub: exit 1, nine assertion failures including two subtests, no errors. The identical focused command passed all eight after implementation. After a bounded chunk-reading refinement, all 24 regression tests passed. Both trial runs produced byte-identical JSON. All four earlier public studies reran with their original recorded output hashes. Compilation exit 0. Same-author evidence; no independent reviewer or CI result.

SHA-256:
- sfs/providers.py: 71ca44f5591911a32e02ca9fd5ec498fa7e62f58d6830b3396ba4a86532d9b0a
- tests/test_providers.py: f64b20cfbdb96710f6f73acdf9b9b62e6c1f414a5654207b3594aeb58689bc6f
- research/provider_trial.py: 3f0a1af0523bf78740608590fb8a0db8145f8da1aad780f23f358dd61aad2d1f
- stdout: fad39c0e05a063655eba757f34cc93d476c79d5bbc8abef9d46581a5ca77664c

## Further exploration, not additional mechanisms

1. Gray failures: a provider can look healthy to one observer and fail a particular consumer. Distinguish provider reachability from verified retrieval and complete application readiness. The same-size corruption fixture illustrates the narrower discrepancy between length checks and content commitments, not the full distributed failure model. Prior art: Huang et al., Gray Failure (HotOS 2017), https://www.microsoft.com/en-us/research/publication/gray-failure-achilles-heel-cloud-scale-systems/ and Panorama (OSDI 2018), https://www.usenix.org/conference/osdi18/presentation/huang . Consider a future bounded consumer-side health study; avoid compulsory polling and speculative failover load.

2. Intrinsic versus extrinsic identity: Software Heritage uses intrinsic content, directory, revision and snapshot identifiers, and its filesystem exposes archive objects. This is a strong alternative for repository-backed immutable information, not a complete logical instance/authority model. See https://www.softwareheritage.org/2020/07/09/intrinsic-vs-extrinsic-identifiers/ and https://docs.softwareheritage.org/devel/swh-fuse/design.html . OCI descriptors similarly bind digest and byte size: https://specs.opencontainers.org/image-spec/descriptor/ . Compare existing object formats before creating another addressing scheme.

3. Seed-bank analogy: biological collections monitor viability and regenerate material as needed. A dormant information environment might be evaluated by its ability to perform a bounded recovery task, not just by the existence of stored parts. FAO genebank standards include monitoring, regeneration and safety duplication: https://www.fao.org/agriculture/crops/thematic-sitemap/theme/seeds-pgr/gbs/en/ . Existing digital preservation and contingency planning already include validation, repair and recovery exercises: https://www.lockss.org/use-lockss/how-lockss-works and https://csrc.nist.gov/pubs/sp/800/34/r1/upd1/final . No novelty claim. Strong objection: biological germination is stochastic, whereas exact digital recovery should be deterministic under declared dependencies. Test whether workload-specific restoration checks detect failures missed by byte audits at equal cost. Experiment 25's missing dependency already motivates this, but no comparative scheduling experiment has been performed.

Prefer ordinary manifests and established storage adapters where sufficient. Next evaluate existing repository-backed immutable objects without installing services; inspect actual dependency closure and bounded retrieval before attempting live federation or larger artifacts.
