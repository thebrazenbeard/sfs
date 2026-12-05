# Experiment 28 — Retention roots, backup coverage and functional recovery

Research fixture only. Uses existing Git, Python, GNU Make and C compiler with self-authored synthetic data in temporary repositories. No production retention changes.

## Question

Can a provider-recognized retention root preserve information used by an independently defined environment, and does a valid provider backup establish that environment's functional recoverability?

Git already provides reachability and explicitly selected bundle coverage. Nix already distinguishes garbage-collection roots and build-time versus runtime dependencies. These are strong conventional alternatives, not evidence that SFS invented retention. See https://git-scm.com/docs/git-bundle , https://git-scm.com/docs/git-fsck , https://nixos.org/guides/nix-pills/11-garbage-collector and https://nix.dev/manual/nix/2.22/command-ref/conf-file . Digital-preservation research also considers preservation of significant properties through functional evaluation: https://timbusproject.net/portal/publications/articles/95-a-measurement-framework-for-evaluating-emulators-for-digital-preservation/ .

## Actual experiment

The existing historical C fixture has five required inputs. Four are committed to the temporary main branch. Its header and canonical snapshot manifest are stored as blobs in a separate retention commit referencing main. A temporary branch is created and read back to establish Git reachability. No prune, garbage collection or retention change on a real repository is performed.

Two bundles are created after the retention branch exists. One includes main only. The other includes main and the retention branch. Both are cloned into new bare repositories. Both pass git fsck --full --strict. Retrieval uses externally supplied manifest bytes, digest, scope and blob locators; for the complete bundle its retained manifest is separately retrieved and checked against that pin. The restored inputs are also compared with ordinary Git blob access.

| Backup | Git integrity | Required inputs | Application |
| --- | --- | --- | --- |
| main only | Pass | 4/5 verified | Not attempted; required header unavailable |
| main and retention branch | Pass | 5/5 verified | Builds and prints historical |
| same complete backup, deliberately unusable compiler configuration | Same verified bytes | 5/5 | Make exit 2; no executable |

The final row uses CC=/bin/false to isolate an external tool configuration dependency, not an actual compiler outage. The staged inputs are checked after failure. A build dependency is not necessarily part of a snapshot's declared content. No performance, equal-cost audit comparison, novel retention mechanism, or production durability established. The ordinary Git mechanisms are sufficient for the tested storage behavior.

A provider root is necessary only under the selected provider's retention model; backup coverage still needs explicit verification. Git fsck correctly validates the selected repository graph; it does not promise coverage of a foreign manifest. Recovery tests must be scoped to the intended operation and permitted environment. Neither successful byte retrieval nor one successful build guarantees all future behavior.

## Reproduction

    python -m research.retention_trial

Two executions produced identical JSON. Python 3.13.5, Git 2.47.3, GNU Make 4.4.1, GCC 14.2.0.

- Source SHA-256: 81a36aa912d66689598f6aec0881997f839f4c2b04bb38b118c6edc6fdeffe9d
- Stdout SHA-256: 79f8ac7b6708fd7b57302a2cd4f7abe19a1d7cc203cef4a40e3a61eefd4f9cfb
- Fixture retention commit: f8982676a4c4abc20a4cb363ba93e0491013b14b
- Original historical snapshot pin: d298ff863ff194f410600b0addbe7a40d086f2aa2bdb419c0e32713d2caf3cda

The study adds no production API or retention manager. Its assertions are research checks, not new red-green unit tests. Existing 29/29 unit tests and compilation passed; five other prior research programs reproduced their recorded digests. The instrumented build regression described below also reproduced its digest.

## Build regression follow-up

The two earlier timeouts recorded in GIT_PROVIDER.md remain adverse evidence. All sixteen existing Python source/test/research blob identities were checked against the prior candidate. In a fresh isolated copy, a diagnostic wrapper around build_trial.run recorded subprocess duration and return status while calling the original run implementation with unchanged arguments, environment, timeout and assertions. The first diagnostic wrapper indexed args[1] for an invocation containing only the executable; this caused a diagnostic IndexError after the first stage and compile succeeded. Corrected only the wrapper to inspect args[1:2].

The corrected diagnostic completed successfully. Three child-stage durations were 1.029, 1.173 and 0.944 seconds. Twelve successful Make calls and twelve executable runs completed, followed by the expected incomplete-workspace Make exit 2. Original build_trial stdout SHA-256 fd582d8642fff4b4c9d2a36f79232139d3908ba470996718c1a2b8407149e63e reproduced exactly. No published production or earlier study source changed. Child timeout remains 15 seconds; diagnostic outer bound 35 seconds for the whole study, distinct from the prior 20-second retry bound.

Current cgroup limits observed: four CPU equivalents, 4 GiB memory. No relevant orphan child observed at initial process inspection. These observations do not establish historical load or explain the earlier timeout. Root cause remains unknown. No clean reproducibility guarantee or merge readiness claimed; the review hold remains. Same-author verification, no independent reviewer or CI.

Diagnostic stderr hashes (local evidence, not included as public raw logs):
- First, faulty wrapper: 2781d232239108da76b41f03b89567a94bdf619bee7c0131f7b2d0788324f98e
- Corrected wrapper: b562c2a3a94969aad8dc81d553768593f24a243749600825a5d531f88001863f

## Design consequence

Keep provider retention, backup selection, trusted descriptor recovery and workload viability separate. Prefer existing provider retention mechanisms with independently checked restore coverage rather than inventing a mandatory new service. A future functional viability descriptor might specify an authorized, bounded operation and its expected observable result, with explicit environmental dependencies. It must not grant execution authority or automatically cause retention mutations. Test meaningful workloads and simple alternatives before introducing such a descriptor.
