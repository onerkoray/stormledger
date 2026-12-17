"""Fetch a checksum-locked file, never unpack archive paths."""

import hashlib, json, tarfile, urllib.request, tempfile, shutil, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
meta = json.loads((root / "data/source.json").read_text())


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check(path):
    if path.stat().st_size != meta["bytes"] or sha(path) != meta["sha256"]:
        raise ValueError(
            "Unrecognized NOAA file. Preserve this edition and use the pinned CSV."
        )


def download(url, file, digest):
    with urllib.request.urlopen(url, timeout=120) as r, file.open("wb") as f:
        shutil.copyfileobj(r, f)
    if sha(file) != digest:
        raise ValueError("remote content changed")


def fetch(dest):
    dest.parent.mkdir(exist_ok=True, parents=True)
    if dest.exists():
        check(dest)
        return
    with tempfile.TemporaryDirectory(dir=dest.parent) as d:
        arc = Path(d) / "noaa.tgz"
        csv = Path(d) / "source.csv"
        try:
            download(meta["archive_url"], arc, meta["archive_sha256"])
            with tarfile.open(arc, "r:gz") as tar:
                item = tar.getmember(meta["member"])
                if not item.isfile() or item.size != meta["bytes"]:
                    raise ValueError("Archive changed")
                with tar.extractfile(item) as src, csv.open("wb") as out:
                    shutil.copyfileobj(src, out)
        except (OSError, ValueError, tarfile.TarError, KeyError) as e:
            print(
                "Archive unavailable or changed. Trying the identical CSV.",
                e,
                file=sys.stderr,
            )
            download(meta["url"], csv, meta["sha256"])
        check(csv)
        csv.rename(dest)


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else root / "local/ibtracs.csv"
    fetch(path)
    print("Verified", path)
