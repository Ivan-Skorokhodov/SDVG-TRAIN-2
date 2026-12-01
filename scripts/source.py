#!/usr/bin/env python3
"""Verify a source directory against upstream Git tree bytes without importing Saleor."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "manifest.json").read_text())


def oid(kind, data):
    return hashlib.sha1(f"{kind} {len(data)}\0".encode() + data).digest()


def inventory(root):
    files = {}

    def walk(directory):
        entries = []
        for path in directory.iterdir():
            mode = path.lstat().st_mode
            name = os.fsencode(path.name)
            if stat.S_ISDIR(mode):
                child = walk(path)
                entry = (name + b"/", b"40000", name, child)
            else:
                if stat.S_ISLNK(mode):
                    data = os.fsencode(os.readlink(path))
                    git_mode = b"120000"
                elif stat.S_ISREG(mode):
                    data = path.read_bytes()
                    git_mode = b"100755" if mode & stat.S_IXUSR else b"100644"
                else:
                    raise ValueError(f"Unsupported filesystem entry: {path}")
                blob = oid("blob", data)
                files[path.relative_to(root).as_posix()] = {
                    "blob": blob.hex(), "bytes": len(data), "mode": git_mode.decode()
                }
                entry = (name, git_mode, name, blob)
            entries.append(entry)
        data = b"".join(mode + b" " + name + b"\0" + child
                        for _, mode, name, child in sorted(entries))
        return oid("tree", data)

    return walk(root).hex(), files


def verify(directory, pin):
    tree, files = inventory(directory)
    if tree != pin["tree"]:
        raise ValueError(f"Expected tree {pin['tree']}, got {tree}")
    return files


def materialize(directory, pin, archive):
    if directory.exists() or directory.is_symlink():
        raise ValueError(f"Destination already exists: {directory}")
    with tempfile.TemporaryDirectory(dir=directory.parent) as temp:
        staging = Path(temp)
        if archive is None:
            archive = staging / "source.tar.gz"
            url = f"https://codeload.github.com/saleor/saleor/tar.gz/{pin['commit']}"
            print(url, flush=True)
            with urllib.request.urlopen(url, timeout=60) as response, archive.open("wb") as out:
                while chunk := response.read(1024 * 1024):
                    out.write(chunk)
        with tarfile.open(archive, "r:gz") as source:
            source.extractall(staging, filter="data")
        extracted = staging / f"saleor-{pin['commit']}"
        verify(extracted, pin)
        extracted.rename(directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verify", "materialize"])
    parser.add_argument("snapshot", choices=MANIFEST["snapshots"])
    parser.add_argument("directory", type=Path)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--index", type=Path, help="Exclusive output path outside source")
    args = parser.parse_args()
    directory = args.directory.absolute()
    pin = MANIFEST["snapshots"][args.snapshot]
    if args.index and args.index.resolve().is_relative_to(directory.resolve()):
        parser.error("--index must be outside source")
    if args.action == "materialize":
        materialize(directory, pin, args.archive)
    files = verify(directory, pin)
    if args.index:
        with args.index.open("x") as out:
            json.dump(files, out, sort_keys=True, indent=2)
            out.write("\n")
    print(json.dumps({**pin, "files": len(files), "bytes": sum(row["bytes"] for row in files.values()),
                      "license_blob": files["LICENSE"]["blob"]}))


if __name__ == "__main__":
    main()
