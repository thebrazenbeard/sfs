# Experiment 25 — Portable manifests and real dependency-oriented builds

## Scope

The candidate manifest module encodes path/reference/digest triples into canonical versioned JSON and restores them against a separately trusted SHA-256 commitment. It contains no physical locator or embedded authority. It is a portable description, not authenticated identity, history, currentness, a sandbox or a complete recovery mechanism. Logical path validation does not establish safe native materialization; hostile resource sizes are unqualified. No general-purpose exporter is included.

## Actual study

Linux, Python 3.13.5, GNU Make 4.4.1, GCC 14.2.0. All C and Make source is self-authored for this synthetic fixture. Two worlds use the same five logical filenames (Makefile, main.c, lib/value.c, lib/value.h, config/version.h) with different header versions. The provider files total 340 bytes.

Each world saves a 529-byte manifest, renames its provider header, then restores from the saved manifest in a fresh Python process supplied with the expected digest, scope and updated locators. The subprocess checks hard-coded fixture expectations; it does not consult the parent's live catalog. No independent software implementation or crash durability is demonstrated.

Verified SFS copying, ordinary copying and symlinks all initially build and execute correctly. Copied input bytes are 316 historical and 313 current in both copy methods. Symlinks copy zero payload bytes. Manifest bytes, metadata and compiler outputs are separate costs; no speed or total allocation measurements.

When the provider header changes, forced recompilation from either copied tree retains the original output, while the symlink tree outputs changed. The SFS reader rejects the changed provider bytes against its pinned commitment. The fixture restores original provider content. This demonstrates a difference between live links and pinned copies, not SFS superiority.

When the scope excludes both configuration headers, the manifest still decodes and stages, but Make exits 2 without an executable. Valid selection is not dependency closure or successful integration. Never widen authority merely to obtain a successful build.

## Evidence

Four new tests initially failed against an unimplemented stub (eight assertion failures including subtests). Full regression now passes 16/16; compileall exits 0. Two prior build executions have byte-identical JSON, and a fresh rerun recovered the same observed values. Same-author verification; CI and independent review outstanding.

    python -m unittest discover -s tests -v
    python -m research.build_trial
    python -m compileall -q sfs research tests

SHA-256:
- sfs/manifest.py: a2fd4671b02444228b20fec2082a4e447850c93ceb2b5ae93c34450a119096fc
- tests/test_manifest.py: 7fe82a2963ad09486c454b7a564f0a24c2fce384a404facb7b75bcc6346ac717
- research/build_trial.py: 95f3fc684e9636c4091ba2492c492d72e297a4ae871b3ce0cef0e279e21cb747
- build stdout: fd582d8642fff4b4c9d2a36f79232139d3908ba470996718c1a2b8407149e63e
- historical manifest: d298ff863ff194f410600b0addbe7a40d086f2aa2bdb419c0e32713d2caf3cda
- current manifest: d7128da372592f663684f9fcd7d843fad0f8e196dedd6567312163935855a0d7

## Realistic architecture

Git worktrees, ordinary copied directories, task-specific build roots and content-addressed stores are strong alternatives. SFS should offer an independently specified view and interchangeable resolution, not replace existing build tools. Next test a generic bounded read-only provider contract and compare a conventional content-addressed manifest using the same workload. A general exporter needs native path containment, explicit lifetime and retention rules, bounded reads and failure handling before use with non-fixture data.

Related documentation: https://git-scm.com/docs/git-worktree ; https://www.gnu.org/software/make/manual/make.html ; https://bazel.build/docs/sandboxing .
