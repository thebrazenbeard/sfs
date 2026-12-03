# Observer-relative custody — executable research slice

An immutable snapshot identifies a logical path, reference and content digest. A trusted caller separately supplies custody claims (claim ID, reference, provider label, locator, native device/inode) and a consumer policy (permitted references, admitted claim IDs, ordered provider labels, byte and attempt bounds). The resolver selects only eligible claims and checks identity on the open file descriptor, bounded bytes and pinned digest. Successful reads return bytes and a receipt binding the manifest digest, logical path, content digest, exact selected claim, supplied policy and prior attempted outcomes. The resolver never writes payloads or changes the snapshot. A PermissionError terminates resolution rather than trying another location.

Run from the repository root:

    python -B -m unittest discover -s tests -p test_custody.py -v
    python -B -m research.custody_trial

Ten focused tests pass on Linux. The eight initial tests against a stub yielded six assertion failures and two receipt attribute errors, then all eight passed unchanged. The final two tests (denial injection and provider exclusion/receipt checks) were added after implementation and passed; they are not red-green evidence. The cross-device test creates a replica on /dev/shm with a distinct st_dev, removes only a disposable source, and resolves the independently admitted replica. The original 15-assertion trial receipt is unchanged. No independent review or full inherited repository suite run is claimed.

Provider names are labels over local files, not actual cloud adapters. Device/inode is local lifetime evidence, subject to reuse; same-ID replacement is not an authenticated custody transfer. The caller controls all claims and policy, including changing a locator under the same claim ID. No durable claim revision history, authenticated principal or admission, revocation, concurrency transaction, adversarial containment, independent hardware fault domain, Windows qualification or actual cross-provider transport is demonstrated. Metadata and provider preference inputs are trusted, and there is no latency deadline. The receipt is a returned value, not a signed or durable event. Do not use for untrusted paths. Ordinary lookup tables plus native IDs and pinned digests can implement these semantics; no unique storage-format advantage is claimed.

Next: make custody admission and revision history independently versioned, connect to existing provider protocol only through competent review of the held branch, and compare functional recovery over multi-artifact environments against an ordinary relational manifest. Keep organization independent of physical placement and consumer selection independent of authority.
