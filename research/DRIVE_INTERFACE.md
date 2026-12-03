# Filesystem-facing read-only interface

The current SFS batch resolver is now exposed through a small local HTTP/DAV subset. The server binds only 127.0.0.1 and accepts an explicitly supplied immutable snapshot, trusted-caller policy and expected custody stamp. GET and HEAD resolve verified bytes directly from current admitted locations. Empty PROPFIND requests at depth 0 or 1 list logical collections and files in reference scope. Discovery is metadata, not proof of content availability. OPTIONS describes the supported methods. Common mutation methods return 405. Unknown and out-of-reference-scope paths return 404, stale custody state 409, and unresolved or corrupt admitted content 503. No automatic refresh of expected state occurs.

Run from the repository root:

    python -B -m unittest discover -s tests -p test_dav.py -v
    python -B -m unittest discover -s tests -v

Three focused tests failed against a stub with HTTP 501 and then passed unchanged. The full reference suite passed 38/38 on Linux. The first failed assertions cover initial reads and write refusal; later assertions are not separately red-first. A separate curl client successfully retrieved both logical paths and listed both worlds through the live disposable loopback server. Tests exercise fallback after corruption, total unavailability, explicit custody reconciliation and server rebind, hidden references, invalid path requests and mutation refusal. Source blob a0e6873c1034ad24bd535b2d5cbdceaa1d4a9319 and test blob 81693fd7750b0193cd2769c6a454c24f159c0393 identify the tested files.

## Scope and outstanding work

This is not a mounted filesystem, complete WebDAV implementation, native image driver, authentication boundary or production HTTP service. Use only trusted disposable or public fixtures: any local process can connect. It does not support arbitrary PROPFIND property bodies, range reads, write semantics, application-compatible native handles, or a comprehensive protocol/security/error-handling audit. A stale expected stamp requires explicit rebind; listing and subsequent retrieval are not one atomic operation. No native Windows or Linux mount was tested; the isolated environment has no FUSE device. No Lappy installation or host mutation occurred. The separate portable-image candidate was inspected but not combined or changed. Next qualify an existing native filesystem adapter on an authorized host and connect the independently versioned workspace/catalog and custody contracts; preserve the conventional baseline and performance profiling obligations.
