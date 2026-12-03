# Persistent custody and consumer-relative functional recovery

The additive SQLite registry stores append-only admit, relocate and retire events. Each write requires an expected global generation and runs under BEGIN IMMEDIATE. Relocation preserves reference, provider and native device/inode; a different physical instance requires a new claim. Retirement binds the current locator and permanently retires that claim ID within the journal. Historical views remain reconstructible after reopening the database. The existing resolver consumes an explicitly supplied admitted view. These are trusted-caller data structures, not an authenticated authority service.

Run from the repository root:

    python -B -m unittest discover -s tests -v
    python -B -m research.custody_trial
    python -B -m research.resilience_trial

The exact inherited reference tests and source blobs were checked against the preceding candidate. Four new registry tests failed against a stub and passed unchanged. Final reference unit suite: 30/30 passed on Linux, including all 16 original and 10 prior custody tests, no skips. The original 15-assertion receipt reproduced exactly. The new trial ran twice with byte-identical results (SHA-256 2ae479f7a95dd8a1f66fea994e0c098db9f026198c60dfafbdda56f5e4b07be0).

## Functional workload

Three pinned inputs (CSV labor records, rate and parts cost), five admitted local file instances, two logical provider labels and three consumer worlds. The ordinary calculation functions consume the verified bytes, not readiness flags. A separate straightforward native-file locator loop verifies identity and content and reproduces every result. All three manifests remain byte-identical throughout.

| Condition | Registry generation | Hours | Estimate | Invoice |
| --- | ---: | ---: | ---: | ---: |
| Initial | 5 | 5 | 120.00 | 200.00 |
| Primary directory relocated without reconciliation | 5 | 5 | 120.00 | unavailable |
| Secondary rate corrupted | 5 | 5 | unavailable | unavailable |
| Rate restored and primary claims reconciled | 8 | 5 | 120.00 | 200.00 |
| Parts claim retired, bytes retained | 9 | 5 | 120.00 | unavailable |

A provider location becoming unavailable does not imply organizational disappearance. Physical existence does not imply currently admitted use. Manifest validity alone is not functional readiness. The baseline matches the measured outcomes; there is no established advantage from a new disk format.

## Limitations

The registry does not authenticate writers, independently verify admission evidence, enforce present authorization when supplied with historical claims, sign events, bind its own identity/generation into individual resolver receipts, or validate its schema against an existing hostile database. Generation is registry-local; the journal is append-only through the API, not tamper-proof. The complete view is replayed from the beginning; no scale, simultaneous-writer, crash/power-loss or damaged-registry recovery qualification. The trial uses a single metadata generation per phase, not an atomic read transaction over physical files. Provider unavailability is a real local directory rename with stale locators, not independent hardware or network loss. The earlier distinct-device test is a logical device test only. The workload is synthetic with explicit dependencies, not autonomous semantic discovery or general application qualification. No native mounting, Windows, cloud or distributed redundancy qualification. The separate portable-workspace candidate and provider hold are untouched.

Next: bind the exact current registry identity and generation into batch resolution, prevent historical-state rollback from being mistaken for current authorization, test competing writers and metadata recovery, and compare functional dependency alternatives across independently implemented providers. Preserve a future native drive realization while keeping these logical semantics independent of the format.
