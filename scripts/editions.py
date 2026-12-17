"""Stage checksum-pinned private inputs, normalize them and rebuild revision tables."""

from pathlib import Path
import json, sys, subprocess, shutil, tarfile, tempfile
from source import root, sha, download
from legacy import normalize
from revisions import build, verify


def checked(path, digest):
    if sha(path) != digest:
        raise ValueError(f"Edition lock mismatch at {path}")


def stage(dest, edition, ref):
    legacy = edition == "v03r09"
    file = dest / ("v3.tgz" if legacy else edition[3:] + ".csv")
    digest = ref["archive_sha256" if legacy else "sha256"]
    if not file.exists():
        with tempfile.TemporaryDirectory(dir=dest) as tmp:
            tgz = Path(tmp) / "archive.tgz"
            candidate = Path(tmp) / "source"
            try:
                download(ref["archive_url"], tgz, ref["archive_sha256"])
                if legacy:
                    candidate = tgz
                else:
                    with tarfile.open(tgz, "r|gz", bufsize=2**20) as f:
                        for m in f:
                            if (
                                m.name == ref["member"]
                                and m.isfile()
                                and m.size == ref["bytes"]
                            ):
                                with candidate.open("wb") as out:
                                    shutil.copyfileobj(f.extractfile(m), out)
                                break
                    checked(candidate, digest)
            except (OSError, ValueError, tarfile.TarError):
                if legacy:
                    raise
                download(ref["url"], candidate, digest)
            candidate.rename(file)
    checked(file, digest)
    return file


def run(dest):
    dest = dest.resolve()
    dest.mkdir(exist_ok=True, parents=True)
    meta = json.loads((root / "data/editions.json").read_text())
    for edition, ref in meta.items():
        raw = stage(dest, edition, ref)
        export = dest / (edition + ".csv")
        if not export.exists():
            with tempfile.TemporaryDirectory(dir=dest) as tmp:
                csv = Path(tmp) / "normalized.csv"
                if edition == "v03r09":
                    normalize(raw, csv)
                else:
                    subprocess.run(
                        [
                            "cargo",
                            "run",
                            "--release",
                            "--locked",
                            "--offline",
                            "--",
                            "normalize",
                            edition,
                            str(raw),
                            str(csv),
                        ],
                        check=True,
                        cwd=root,
                    )
                checked(csv, ref["normalized_sha256"])
                csv.rename(export)
        checked(export, ref["normalized_sha256"])
    out = dest / "derived"
    build(dest, out)
    verify(out, out / "revision.js")
    for name in ("revision_panel.csv", "revision_events.csv"):
        checked(out / name, sha(root / "data" / name))
    print("PASS both revision CSVs reproduce byte for byte")


if __name__ == "__main__":
    run(Path(sys.argv[1]) if len(sys.argv) > 1 else root / "local/editions")
