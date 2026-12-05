# Portable-to-native SFS roadmap

Status: agreed research direction, 2026-12-03; proposed for repository review. No production format selected.

## Governing objective

A filesystem could be something that uses storage rather than something that storage contains. SFS should have a logical identity, versioned information identities and contextual relationships independent of any single physical realization. A hosted container and a native formatted volume are complementary milestones, not competing definitions of SFS. Native formatting is an eventual project requirement; it is not a prerequisite for an SFS environment to exist.

## Milestones and acceptance

1. **Hosted read/write volume.** Develop a bounded SFS volume engine against a disposable ordinary file hosted by an existing filesystem (initially NTFS-compatible, with Linux fixtures). Use a raw image or existing virtual disk wrapper as appropriate; neither a particular VHD wrapper nor a guest NTFS filesystem is required. Implement creation, lookup, reads, writes, deletion, shared references, free-space accounting, bounded reclamation and recovery. Exercise mixed file sizes, near-full operation, interruption, corruption isolation and repeated updates. Compare space/write amplification and correctness with simpler established alternatives.
2. **Portable realization.** Reopen the same volume bytes at a different host path and on another eligible host; then test migration or reconstruction on a different provider. Preserve logical volume identity, artifact/version identity, relationships, pinned references and exact content. Keep physical locators and authority separate. Copying a volume creates another physical realization, not permission for unsynchronized concurrent writable replicas. Distinguish byte-identical relocation from conversion; conversion must preserve independently specified semantic invariants. Verify portability from the first milestone, not as an afterthought.
3. **Conventional application access.** Expose the same volume via a separately qualified OS-facing adapter, starting in a disposable environment. Verify ordinary file operations with real applications, name/case semantics, open handles, concurrent access, durability, permissions and error reporting. Assess existing userspace filesystem interfaces before a kernel driver. Ordinary operations must not depend on AI, network services or automatic execution of informational entities. Windows and Linux interoperability is a goal, not a current claim.
4. **Native formatted storage.** Reuse the logical volume model and, where feasible, the same block format on a partition or dedicated device. Validate device geometry, alignment, flush/barrier semantics, torn and reordered writes, recovery tooling, format identification, safe capacity management and OS integration on disposable images before separate physical-device qualification. A formatter and driver are distinct capabilities. No physical-device formatting, mounting, installation or migration is authorized by this roadmap.
5. **Beyond native realization.** Explore independent storage providers, composable informational environments and optional semantic/behavioral facilities. A full operating system is a possible separate research direction, not a prerequisite or a committed next step. Demonstrate usefulness against conventional filesystem/database/object-store combinations before expanding scope.

## Cross-cutting invariants

- The same logical object can participate in independently evolving namespaces without compulsory content duplication; live, pinned and derived bindings must be distinguished.
- Logical identity, exact byte commitment, physical custody, representation, availability, and authority are separate. Recovery must not silently resurrect revoked authority.
- Reclaim an extent only when no retained recovery root, pinned version or active reader requires it. Crash consistency does not imply physical redundancy. Structural recovery must not require every unrelated payload to be intact.
- Treat a portable image as one possible realization, not a mandatory container topology. Keep conventional providers and V-RAID research independently useful.
- Measure portability, bounded space use, recoverability and semantic fidelity across stages; do not equate a successful mount or a favorable single-file fixture with completion.
- Do not freeze an on-disk specification before adverse workloads and simpler alternatives are tested. Preserve adverse evidence and existing review holds; this roadmap neither qualifies nor supersedes the provider research candidate.

## Immediate next experiment

Use an isolated regular-file image to check that moving or copying its bytes to a new backing path preserves volume and object identities and multiple namespace bindings in a fresh process. Include changed payloads, pinned versions, safe reclamation, full-volume rejection and unrelated corruption; compare with a straightforward manifest plus ordinary files. A successful small fixture is feasibility evidence only, not native-device, concurrent-writer or power-loss qualification.
