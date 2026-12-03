# Candidate architecture v0.1

Status: exploratory, not a selected production design.

## Separate concerns

1. Identity: an artifact reference names a particular logical instance/version; identical bytes do not imply identical identity.
2. Commitments: a content digest states which exact bytes are expected, not where they are or whether they remain recoverable.
3. Realization: provider locations, fragments, replicas or reproducible recipes are separate from identities and paths.
4. Worlds: bindings between logical paths and references can vary independently of realization.
5. Composition: an independently defined domain may share references with others; bridges express candidate directional relationships.
6. Consumer: the recipient selects relevant information according to its own context, requirements and eligible scope.
7. Consumption: actually retrieve and verify content. Visibility does not imply availability, acceptance or use.
8. Integration: demonstrate that the consumed result changes a useful operation correctly. No authority follows from selection, inference or a declared capability.

A V-RAID member is a conceptual information environment, not necessarily a disk image, physical device, or protection group. Multiple members may overlap. Physical capacity, failure domains, redundancy, authority and durability must be measured separately. Do not count virtual members as independent physical replicas.

## Reference slice

The Python model uses explicit immutable descriptors with caller-chosen version references, declared tags and SHA-256 commitments. Bindings name a domain, path and reference. A bridge permits a source domain to be considered by a target domain; direct links only, no implicit transitive authority. Consumer required tags are exact set inclusion, not semantic inference. The trusted caller supplies the eligible reference scope; no authentication is implemented.

Project filters by scope, direct bridge and tags before detecting visible path collisions. It returns an immutable tuple of sorted path/reference pairs. It does not fetch content. Hidden collisions are ignored in this bounded fixture; global catalog errors may still leak information. Path validation is only a small logical grammar, not a safe native path mapper.

Read resolves a path in a supplied view, rechecks caller-supplied scope and verifies candidate payloads against the descriptor digest. It returns exact bytes or fails. Moving the supplied copies can preserve a view, but this is not live migration or storage durability. The trusted catalog must retain the same descriptor for a version reference across calls. The prototype does not establish that continuity, authenticate the scope, or verify that a caller-supplied view actually came from project. It assumes immutable, correctly typed inputs and bounded copies.

Historical views pin references but cannot guarantee that the underlying payload survives. No destructive operation is provided. No background routing, automatic consumption or execution exists. Case sensitivity, Windows names, Unicode normalization, concurrency, crash consistency, signed metadata, ACLs, quota enforcement, revocation timing and provider failure domains remain unqualified.

## Credible alternatives

A. Federate conventional filesystems and repository views; rely on their existing semantics.
B. Define logical instances and behavior independently, with interchangeable providers.
C. Use ordinary indexed databases and event subscriptions for consumer-driven selection, exposing a filesystem view only when it helps.

The reference slice can be discarded if C provides the same observable benefit with less complexity.

## Experiments to discriminate

- Compare a native read-only filesystem adapter with a simple event-driven query on identical data, permissions, costs and tasks.
- Compare migration by block indirection against pathname replacement and existing open-handle behavior.
- Test heterogeneous providers, lost roots, shared dependencies, changing capacity and recovery guarantees.
- Treat dynamic composition as a constrained planning problem: pairwise matches need not be globally feasible. Verify each proposed route against actual behavior, not metadata alone.
- Test changes of consumer understanding on previously unseen unannotated material; separate retrieval quality from reasoning and retained learning.

## Bound snapshot follow-up (candidate)

Use Snapshot.capture and Snapshot.read for the stronger trusted-process snapshot contract described in [bound views](../research/BOUND_VIEWS.md). The original low-level projection/read pair remains a weaker baseline; do not pass externally invented views, catalogs or locators to it. The new interface binds the selected commitment to the path, not to a provider. Authority and trusted locator resolution are still external requirements. Ordinary SQLite selection remains a viable alternative. Coalition composition must not automatically widen the common readable scope.

## Portable descriptor and application boundary

The candidate canonical JSON manifest represents a frozen path/reference/digest map independent of current physical locators. Its externally supplied expected hash binds exact descriptor bytes; no authenticated identity, authority, durable history or currentness follows. Keep a separate resolution mapping and legitimate scope. See [Experiment 25](../research/BUILD_TRIAL.md). Explicit dependency closure is not guaranteed by selection. Prefer established staging mechanisms and distinguish pinned copies from live links. Storage adapters should be optional; [StoreOne](../research/STOREONE.md) is a useful precedent, not a required dependency.

## Bounded providers (candidate)

The optional `read_verified` interface preserves the snapshot while attempting interchangeable trusted read-only providers. LocalFiles and CAS are reference adapters, not a service or a sandbox. See [contract and comparative evidence](../research/PROVIDERS.md). A permission denial terminates this resolver; missing, corrupt or oversized data can be followed by another already-authorized provider. Bounds apply to conforming adapters and one call, not hostile providers or wall-clock time. Keep the original Snapshot.read as a weaker compatibility interface. Ordinary verified manifests remain a credible baseline.

## Repository-backed realization and retention

Optional Git blob resolution can use an existing object database without a checkout. Preserve the separate SHA-256 payload commitment, trusted locator/scope and explicit retention obligation. An external SFS reference is not a provider-recognized preservation root. See [Experiment 27](../research/GIT_PROVIDER.md) for the actual bundle omission and alternate CAS recovery. No production retention mutation or guarantee is implemented.

## Preservation and functional viability (research)

A logical reference is not a provider-recognized retention root, and a recognized root does not imply inclusion in a selected backup. [Experiment 28](../research/RETENTION_TRIAL.md) demonstrates this using existing Git mechanisms. Distinguish provider graph integrity, declared workspace completeness and execution under a specified environment. A functional viability contract remains exploratory and must not confer authority or mutate retention automatically.
