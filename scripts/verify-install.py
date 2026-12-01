"""Verify the SDVG package resolved by the runner against the pinned wheel."""
import hashlib
from importlib.util import find_spec
from pathlib import Path
import sys
from zipfile import ZipFile

wheel = Path(sys.argv[1])
expected_digest = sys.argv[2]
digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
if digest != expected_digest:
    sys.exit("SDVG wheel SHA-256 mismatch")

spec = find_spec("sdvg")
if spec is None or spec.origin is None:
    sys.exit("Cannot locate the installed SDVG package")
package = Path(spec.origin).parent
if not package.resolve().is_relative_to(Path(sys.prefix).resolve()):
    sys.exit("SDVG resolves outside the selected virtual environment")

with ZipFile(wheel) as archive:
    expected_files = {
        name.removeprefix("sdvg/"): name
        for name in archive.namelist()
        if name.startswith("sdvg/") and not name.endswith("/")
    }
    installed_files = {
        path.relative_to(package).as_posix()
        for path in package.rglob("*")
        if path.is_file() and "__pycache__" not in path.relative_to(package).parts
    }
    if installed_files != expected_files.keys():
        sys.exit("Installed SDVG file set differs from pinned wheel")
    for relative, member in sorted(expected_files.items()):
        if (package / relative).read_bytes() != archive.read(member):
            sys.exit(f"Installed SDVG file differs from pinned wheel: {relative}")
print(f"Verified SDVG package against wheel sha256:{digest}")
