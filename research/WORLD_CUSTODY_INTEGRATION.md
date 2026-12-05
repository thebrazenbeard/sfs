# Integrating portable worlds with external custody

This research candidate is stacked on external-custody head dc9114ba48d5dfd578bd1b95314c7a5e39d95cc1. It imports the existing portable_workspace subtree from a0424deab3f6635ccfaf5606504ab2ca4a579abb; only workspace.py changes within that subtree. This is a reviewable source composition, not a merge of the donor PRs.

## Current-state binding

CatalogStamp binds a volume, its current head and SHA-256 of the validated canonical catalog. Optional expected= on Workspace.rename, fork and publish_branch binds an edit to the caller's observed catalog. Legacy callers remain supported. SQLStore checks the bound state inside its existing BEGIN IMMEDIATE transaction before inserting a revision or advancing its head. ImageStore retains its single-trusted-writer contract and exact root-head checks; no concurrent image writer qualification is implied.

sfs.workspace_link.capture maps the selected world into a canonical snapshot using existing revision IDs and digests. Both catalog and registry commitments are explicit. read_batch checks the current world against the complete captured descriptor, calls the existing bounded Registry.resolve_batch implementation, and rechecks the workspace afterward. WorldReceipt records the view and actual custody batch receipt. The original storage engines and resolver are reused. HistoricalImageStore is not admitted as a current workspace through this interface.

A published revision does not automatically gain an external custody claim. Until explicit admission, an external read can fail even though the existing workspace can read its own embedded payload. The old revision remains accessible to worlds which still select it. The demonstration retains internal image/BLOB content, and is not a proof that physical payload copies are globally eliminated.

## Reproduction

From repository root on Python 3.14:

    python -B -m unittest discover -s tests -v

From research/portable_workspace (generate the sample only if absent):

    python -B make_demo.py sample.img --sample
    python -B -m unittest -v test_workspace test_branch test_branch_cli test_coherence test_consumer test_membership test_membership_cli test_recovery test_boundaries test_export

The bounded Windows trial used disposable regular files and SQLite databases. Both SQLStore and ImageStore demonstrated independent world edits and external reads, stale view and registry rejection, relocation without changing the world revision, explicit admission of a branch's new revision, and continued access to the old source. A copied SQL catalog with the same volume and generation but different organizational state was rejected. A deliberately failing SQLite update trigger tested transaction rollback after the attempted payload insertion: payload count and catalog commitment were unchanged. This is transaction fault injection, not physical power-loss qualification.

Before the guards were implemented, the initial interface accepted stale rename requests, divergent same-generation state and stale view reads (five assertion failures across the two stores). A separate test cleanup error exposed unclosed SQLite connections in the test fixture on Windows; the test now closes those connections without changing its behavioral assertions. The four final integration tests passed. Not every later assertion was separately observed failing before implementation.

Fresh root suite: 46 tests, 45 passed, one cross-device skip (no distinct writable device available), zero failures. Selected workspace regression suite: 27 passed, including both CLI tests after generating their required sample, and the existing 33-cut catalog recovery trial (32 old, one new). The unmodified donor's full 39-test baseline had 37 passes and two missing-sample errors; those two tests pass in the candidate with the fixture present. The candidate's entire 39-test workspace suite was not rerun; 12 unchanged lower-level tests were exercised only in the donor baseline.

## Boundaries

This is not a cross-store atomic transaction, distributed commit protocol, authenticated authorization boundary, general-purpose write-through filesystem or production driver. The stamp is a trusted caller commitment, not a proof of authority or an external rollback anchor. Capture and read are optimistic checks; a later change is possible, and returned bytes cannot be revoked. External custody remains separately admitted and the workspace's legacy mutation methods can still be invoked without an expected stamp. The current HTTP/DAV drive prototype is unchanged; it does not automatically follow these new catalog changes. Both catalog and custody guards are global and may invalidate unrelated consumers. The image engine remains single-writer. No actual network partition, physical disk failure, power-loss or independent hostile review is established. No new performance superiority or native disk-format claim is made.

Next: explicit staged publication/admission recovery across the two stores, a world-bound file client, and controlled write intent with a conventional baseline. Keep storage and organization independently committed; do not disguise incomplete external publication as success.
