"""Create a disposable regular-file demonstration image."""
import argparse, gzip, hashlib
from pathlib import Path
from test_consumer import fixture
from workspace import ImageStore

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    parser.add_argument('--sample', action='store_true', help='extract exact historical sample fixture')
    args = parser.parse_args()
    if args.image.exists() or args.image.is_symlink():
        parser.error('destination must not exist')
    if args.sample:
        data = gzip.decompress(Path(__file__).with_name('sample.img.gz').read_bytes())
        if hashlib.sha256(data).hexdigest() != '2550d26b17fdbfa22c66385d48b17666b8875f0c5d1202827c0a038368f421cd':
            raise ValueError('sample fixture integrity failure')
        with args.image.open('xb') as f:
            f.write(data)
    else:
        fixture(ImageStore, args.image)
