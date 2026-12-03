"""Optional adapter for trusted, complete local SHA-1 Git object databases."""
import os
from pathlib import Path
import re
import subprocess

from sfs.providers import SizeLimit, Unavailable


class GitBlobs:
    def __init__(self, repository, objects):
        self.repository = Path(repository).absolute()
        self.objects = dict(objects)

    def _git(self, *args, data=None):
        env = {k: v for k, v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT='0', GIT_ALLOW_PROTOCOL='', LC_ALL='C')
        result = subprocess.run(['git', '--no-replace-objects', '--no-lazy-fetch',
                                 '--git-dir=' + str(self.repository), *args],
                                input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                env=env, timeout=10)
        if result.returncode or result.stderr:
            raise RuntimeError('Git read failed; no fallback on ambiguous failure')
        return result.stdout

    def read(self, ref, digest, max_bytes):
        oid = self.objects.get(ref)
        if oid is None:
            raise Unavailable('no object locator')
        if not re.fullmatch(r'[0-9a-f]{40}', oid):
            raise ValueError('expected full SHA-1 object identifier')
        info = self._git('cat-file', '--batch-check', data=(oid + '\n').encode('ascii'))
        if info == (oid + ' missing\n').encode('ascii'):
            raise Unavailable('object missing')
        match = re.fullmatch(rb'([0-9a-f]{40}) ([a-z]+) ([0-9]+)\n', info)
        if not match or match[1].decode('ascii') != oid:
            raise RuntimeError('unexpected Git object metadata')
        if match[2] != b'blob':
            raise ValueError('not a Git blob')
        size = int(match[3])
        if size > max_bytes:
            raise SizeLimit('Git blob too large')
        payload = self._git('cat-file', 'blob', oid)
        if len(payload) != size:
            raise RuntimeError('Git blob size changed')
        return payload
