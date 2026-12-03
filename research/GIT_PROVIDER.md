# Experiment 27 — Repository-backed realization and retention

Candidate, not production qualification. Local Linux, Python 3.13.5, Git 2.47.3, GNU Make 4.4.1, GCC 14.2.0.

The optional GitBlobs adapter maps logical references to full SHA-1 Git blob identifiers in a caller-supplied trusted local Git object database. Git metadata is checked for object type and declared size before reading. No checkout, branch lookup, filters or lazy fetch is requested. The existing resolver independently verifies the complete SHA-256 payload and scope. Missing objects can fall back; malformed locators, non-blob types and ambiguous Git failures stop resolution. Git must already be installed and support the flags used. Only complete, trusted, stable local SHA-1 repositories are in scope; no remote, partial clone, SHA-256 Git repository, hostile config, hostile executable, symlink, alternates, concurrent mutation or LFS interpretation qualification. The command uses a ten-second subprocess timeout per invocation, not an end-to-end deadline. Subprocess output is captured in memory after the metadata preflight; the limit assumes conforming Git and a stable object database, not a hard memory or hostile-output bound. No runtime authentication or retention guarantee.

## Actual trial

The existing self-authored C fixture was committed twice in a temporary Git repository. The main branch history was bundled and restored into a bare repository. Five files per world were retrieved both through SFS and ordinary Git show at exact commits, with independent SHA-256 comparisons. Both produced identical bytes and the intended historical/current executable output. Four builds succeeded per trial; two trial receipts identical. Historical/current manifest commitments are identical to Experiment 25. No performance or unique architectural advantage demonstrated.

A 35-byte blob that was not reachable from either commit was readable through its SFS reference in the original database. The bundle clone omitted it. A separate CAS copy recovered the same bytes through the unchanged SFS snapshot. No Git prune, real provider failure, or destructive production action was exercised.

The counterexample distinguishes a logical reference, provider reachability, a provider-recognized retention commitment and independently verified restoration. Git garbage collection may remove unreachable objects; a manifest external to Git does not automatically protect them. Git bundle coverage is selected by reachable history, not all data a separate system happens to reference. See https://git-scm.com/docs/git-cat-file , https://git-scm.com/docs/git-gc and https://git-scm.com/docs/git-bundle . Nix garbage collector roots are a useful existing preservation model: https://nix.dev/manual/nix/2.35/package-management/garbage-collector-roots . Software Heritage distinguishes intrinsic identifiers and context qualifiers: https://docs.softwareheritage.org/devel/apidoc/swh.model.swhids.html . These are precedents, not adopted dependencies.

The next useful research question is how to express preservation obligations in mechanisms providers actually recognize, and how to verify that a backup captures the required functional closure. A mere assertion or external digest must not count as a retention acknowledgment. Do not silently create Git refs, pins, copies or retention changes on real providers.

## Reproduction and adverse regression

    python -m unittest discover -s tests -v
    python -m research.git_trial
    python -m compileall -q sfs research tests

Five new focused tests failed against a stub (five assertion failures), then passed on the identical command. Full 29/29 unit tests passed, and compilation passed. Two Git trials gave identical receipts. Four previous studies (overlap, selection_baseline, workspace_trial, provider_trial) reproduced their recorded output digests. The previous build_trial hit its existing 15-second child-stage timeout, and a single retry reached the enclosing 20-second limit (exit 124). Cause not isolated; do not classify this as a clean research regression sweep or assume it is unrelated to the candidate. Prior recorded passes remain historical evidence. Same-author only; independent review and CI outstanding. Draft remains held for review.

SHA-256:
- sfs/git_provider.py: d7e94fd66581ae839ef74ed1880fe06f53422d049d44246427f77dfe76f059d4
- tests/test_git_provider.py: 8328eff404324d9f678573eabf4f336d2c8d8168bc587e6309f9036999acbc6f
- research/git_trial.py: 5fa1c0a6cd7843fec78c0bef3fa2192bf75a65b318511e84550227ba2e8c1613
- trial stdout: 73571348284ae41250bb62dec2f0529dbb53060ab36602869669ce8d2be73d2d
