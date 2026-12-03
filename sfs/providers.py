"""Bounded read-only adapters for trusted, stable locators; not a sandbox."""
from hashlib import sha256
from itertools import islice
from pathlib import Path
import re
import stat
from typing import Protocol


class Provider(Protocol):
    def read(self, ref: str, digest: str, max_bytes: int) -> bytes:
        """Return complete bytes within limit, or raise an explicit failure."""
        ...


class Unavailable(LookupError):
    pass


class SizeLimit(ValueError):
    pass


class ReadFailure(LookupError):
    def __init__(self, outcomes):
        self.outcomes = tuple(outcomes)
        super().__init__('no verified provider within attempt budget')


def _read_file(path, limit):
    path = Path(path)
    if not stat.S_ISREG(path.stat().st_mode):
        raise Unavailable('not a regular file')
    with path.open('rb', buffering=0) as stream:
        # Trusted locators only. The preceding stat/open is not race-safe.
        data = bytearray()
        while len(data) <= limit:
            chunk = stream.read(min(65536, limit + 1 - len(data)))
            if not chunk:
                break
            data.extend(chunk)
    if len(data) > limit:
        raise SizeLimit('payload too large')
    return bytes(data)


class LocalFiles:
    def __init__(self, paths):
        self.paths = dict(paths)

    def read(self, ref, digest, max_bytes):
        if ref not in self.paths:
            raise Unavailable('no locator')
        return _read_file(self.paths[ref], max_bytes)


class CAS:
    def __init__(self, root):
        self.root = Path(root)

    def read(self, ref, digest, max_bytes):
        if not re.fullmatch(r'[0-9a-f]{64}', digest):
            raise ValueError('invalid digest')
        return _read_file(self.root / digest, max_bytes)


def read_verified(snapshot, path, scope, providers, *, max_bytes, max_attempts):
    """Resolve exact bytes with bounded attempts; never bypass a denial."""
    if type(max_bytes) is not int or not 0 <= max_bytes <= 64 * 1024 * 1024:
        raise ValueError('max_bytes must be between 0 and 64 MiB')
    if type(max_attempts) is not int or max_attempts <= 0:
        raise ValueError('max_attempts must be positive')
    ref, digest = {p: (r, d) for p, r, d in snapshot.entries}[path]
    if ref not in scope:
        raise PermissionError('reference not permitted')
    outcomes = []
    for provider in islice(providers, max_attempts):
        try:
            payload = provider.read(ref, digest, max_bytes)
        except PermissionError:
            raise
        except SizeLimit:
            outcomes.append('limit')
            continue
        except (Unavailable, OSError):
            outcomes.append('unavailable')
            continue
        if type(payload) is not bytes:
            raise TypeError('provider must return bytes')
        if len(payload) > max_bytes:
            outcomes.append('limit')
        elif sha256(payload).hexdigest() != digest:
            outcomes.append('integrity')
        else:
            return payload
    raise ReadFailure(outcomes)
