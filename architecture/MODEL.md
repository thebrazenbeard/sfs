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

## Independently versioned custody and functional recovery (candidate)

A logical reference and its pinned bytes are distinct from custody claims. A claim names a provider label, locator and scoped native instance identity. The custody journal records explicit admission, same-instance relocation and terminal retirement, separately from organizational revisions. Cross-provider or changed-native-instance copies receive distinct claim IDs. These operations record trusted-caller declarations; they do not independently prove authority or transfer.

A consumer supplies allowed reference and claim sets and ordered provider preferences. Resolve only within these sets, verify the native instance on the open file descriptor and compare pinned bytes. Missing or corrupt eligible locations can trigger bounded fallback; permission denial stops it. An immutable manifest can outlive all current custody locations. Historical custody views are evidence, not current permissions. The present prototype does not enforce that distinction against a caller supplying old claims.

Functional availability is relative to a consumer operation and its dependency/compatibility constraints, not the mere fraction of surviving files. The [functional recovery trial](../research/FUNCTIONAL_RECOVERY.md) demonstrates selective continuation and explicit unavailable outcomes with actual computations. Its conventional locator baseline matches each outcome. Retain ordinary storage and filesystem operations; native SFS format and OS adapters remain research goals, not prerequisites for the logical architecture. V-RAID must separately qualify independence of failure domains, metadata recoverability, authority, and operation-level recovery. No present evidence establishes distributed durability or semantic autonomy.

## Exact current-state binding (candidate)

A registry stamp binds a locally persistent ID, generation and ordered journal commitment. Current batch resolution compares the caller-expected stamp under a SQLite write reservation and consumes only the active claims reconstructed at that state. An old view is still inspectable but cannot be passed as the current batch's claim set. This is a trusted-caller consistency guard, not authentication or rollback protection without an external trusted stamp. Returned bytes are not revocable; physical files and later effects are outside the metadata transaction. See [current batch](../research/CURRENT_BATCH.md).

Apply the same exact-state principle to future observer projections: commit only against the presently admitted context, source revision vector, rule revision and applicable authority state. Separate relevance, visibility, validity, availability and permission. Preserve stable artifact identity across immutable content revisions. Lineage can demonstrate shared evidence but disjoint recorded roots alone do not establish independent observations. These observer/provenance contracts are prospective, not functionality established by the batch tests.
