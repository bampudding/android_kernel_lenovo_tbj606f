"""Write an Android sparse image without inferring a partition size."""
import argparse
import mmap
from pathlib import Path
import struct


BLOCK = 4096
HEADER = struct.Struct("<I4H4I")
CHUNK = struct.Struct("<HHII")
ZERO = bytes(BLOCK)


def pack_sparse(src, dst, expected_size):
    if src.stat().st_size != expected_size or expected_size % BLOCK:
        raise ValueError("Raw image does not fill the expected partition")
    if not expected_size or expected_size // BLOCK > 0xffffffff:
        raise ValueError("Invalid Android sparse image size")
    with src.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as source:
        extents = []
        start, last = 0, None
        for offset in range(0, len(source), BLOCK):
            used = source[offset:offset + BLOCK] != ZERO
            if last is not None and used != last:
                extents.append((last, start, offset))
                start = offset
            last = used
        extents.append((last, start, len(source)))
        with dst.open("xb") as output:
            output.write(HEADER.pack(0xed26ff3a, 1, 0, HEADER.size, CHUNK.size, BLOCK,
                                     expected_size // BLOCK, len(extents), 0))
            for used, start, end in extents:
                data_len = end - start if used else 0
                output.write(CHUNK.pack(0xcac1 if used else 0xcac3, 0, (end - start) // BLOCK,
                                        data_len + CHUNK.size))
                if used:
                    for offset in range(start, end, 1024 * 1024):
                        output.write(source[offset:min(end, offset + 1024 * 1024)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("sparse", type=Path)
    parser.add_argument("size", type=int)
    args = parser.parse_args()
    pack_sparse(args.raw, args.sparse, args.size)
