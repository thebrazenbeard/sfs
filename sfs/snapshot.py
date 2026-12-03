"""Bound read-only views over trusted local file locators; not an access sandbox."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from sfs.model import project


@dataclass(frozen=True)
class Snapshot:
    entries: tuple[tuple[str, str, str], ...]

    @classmethod
    def capture(cls, catalog, members, bridges, consumer, scope):
        catalog = tuple(catalog)
        view = project(catalog, members, bridges, consumer, scope)
        digests = {item.ref: item.digest for item in catalog}
        return cls(tuple((path, ref, digests[ref]) for path, ref in view))

    def paths(self):
        return tuple(path for path, _, _ in self.entries)

    def read(self, path, scope, copies):
        ref, digest = {p: (r, d) for p, r, d in self.entries}[path]
        if ref not in scope:
            raise PermissionError('reference not permitted')
        corrupt = False
        for locator in copies.get(ref, ()):
            try:
                payload = Path(locator).read_bytes()
            except OSError:
                continue
            if sha256(payload).hexdigest() == digest:
                return payload
            corrupt = True
        if corrupt:
            raise ValueError('no verified copy')
        raise LookupError('no readable copy')
