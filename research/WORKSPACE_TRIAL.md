# Temporary manifestation and ordinary applications

Exploratory study (Experiment 24), 2026-12-03. Linux, Python 3.13.5, GNU grep 3.11. Synthetic self-authored fixture. No native filesystem or authenticated access boundary.

## Question and competing explanation

Can an independently defined snapshot be presented as a normal directory to an unmodified application? Does that improve upon direct access to the same eligible information?

The competing explanation is a conventional file-list adapter plus explicit result-name mapping. Both should obtain identical results when they have the same information and scope. Filesystem materialization may add duplication without adding retrieval power.

## Results

Two observer contexts selected different versions at the same two logical paths: archive/alias.txt and lab/report.txt. Each context referenced one 10-byte payload. An additional 13-byte artifact was outside both supplied scopes. The actual provider held 33 payload bytes total.

For each context:
- GNU grep recursively searched the two temporary workspace files and returned two logical-path matches.
- GNU grep on the single unique provider file, with explicit logical-name mapping, produced identical results.
- The temporary tree added 20 payload bytes, excluding filesystem metadata and allocation overhead; direct access needed no such copy.
- The hidden artifact was absent from the temporary tree.
- Changing a copied alias did not change the other copy or the source, even though both logical names referred to one artifact. The export therefore does not preserve mutable alias behavior.
- A subsequent read with empty scope was denied by the SFS API, but an already exported copy could still be read.
- After the temporary directory was removed, an already-open Linux file handle still yielded the original bytes.

The last two observations disprove the stronger idea that a context change or disappearance of a virtual path automatically revokes access to information previously delivered. They do not establish a new operating-system mechanism.

The experiment establishes compatibility with one existing file-oriented program, not superior performance or general application compatibility. Provider files were stable during the direct baseline's integrity check and grep invocation; there is no atomic check-and-open guarantee. The baseline rechecks digests for each logical path, so one grep target is not a count of all physical reads. Both use caller-supplied scope and hard-coded safe synthetic paths. No real permissions, hostile process isolation, concurrent mutation, crash cleanup, Windows behavior or capacity policy is established. The workspace code is a fixture, not a reusable arbitrary-path exporter.

## Design implications

Treat temporary manifestation as a distinct realization with its own lifetime and retention obligations. A copy, a shared mutable alias, and a revocable mediated handle are different contracts. Removing a namespace entry does not erase knowledge or previously delivered bytes. Define whether a consumer can retain, export, mutate or disclose information before promising a stronger access guarantee. Do not infer revocation, secure erasure or authority from directory cleanup.

Build systems already use task-specific workspaces: Bazel constructs action-specific execution roots and supports symlink-based staging (https://bazel.build/versions/7.7.0/docs/sandboxing); Nix supports builds with restricted filesystem views (https://nix.dev/manual/nix/2.31/command-ref/conf-file.html). The present trial is a temporary copy tree, not equivalent to their isolation mechanisms.

For SFS, prefer direct or indexed access when the consumer supports it; consider a projected/materialized tree when a program needs a stable hierarchical interface. Further research should compare actual dependency resolution or an unmodified multi-file application against a conventional staged tree, symlink projection and explicit adapter. Avoid adding a native driver until the benefit justifies it.

## Reproduction

From repository root with GNU grep on Linux:

    python -m unittest discover -s tests -v
    python -m research.workspace_trial
    python -m compileall -q sfs research tests

The existing 12 tests passed. The new study ran twice, with byte-identical JSON; compilation exited 0. It contains assertions but is not a new production feature or red-green test suite. Same-author verification, no independent reviewer.

- research/workspace_trial.py SHA-256: bd088c264f361a1d6fd62ddf3931f89d4453a9219c8fb9ffcfcc4b260fc4c555
- stdout SHA-256: b9af32600fab797d5a9c78c97d2394b6af3cdc628273312d12b523263b7d47bb
