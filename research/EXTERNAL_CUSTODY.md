# External custody: bounded local experiment

Run from the repository root:

    python -B -m research.custody_trial

Python 3.13.5, Linux. Fifteen assertions passed on three runs with byte-identical JSON (SHA-256 27bb646707784048d2c83191c1774c9a0fe8b96d7eab38d66ef0f51ad7111e18). The experiment uses the unchanged snapshot, manifest and model modules at 1d4733af1eb26c0e0db0cce53eddd38ce3af8a76, disposable synthetic files and an in-memory SQLite locator table.

Two organizational worlds retain their exact manifests after a file rename. Old locators fail, changing the locator restores reads without a payload copy, a symbolic link becomes stale, and a hard link remains live but follows a later content edit. A verified replica restores pinned content. An equal-byte copy has a distinct native file identity. A deliberately misattributed identical-byte locator is accepted by the existing trusted-caller reader. Therefore content integrity does not establish physical instance identity or legitimate custody transfer.

A conventional SQLite locator list plus digest check matches the tested retrieval results. No unique SFS storage advantage is established. No automatic discovery, authenticated authority, durable locator history, adversarial bounded read qualification, cross-device/provider transfer, independent failure domain, V-RAID durability, or native integration is established. Inherited suites were not rerun. This study makes no changes to existing implementations or held provider candidates.
