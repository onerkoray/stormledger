"""Read the v03r09 per-storm netCDF archive without extracting tar paths."""

from collections import Counter
from pathlib import Path
import sys, tarfile, csv, io, json, math
from source import root, sha

ALLOWED = set(
    "hurdat_atl hurdat_epa atcf cphc jtwc_wp jtwc_sh jtwc_io jtwc_ep jtwc_cp".split()
)
REGIONAL = set("tokyo cma hko newdelhi reunion bom nadi wellington".split())


def unpack(s):
    return s.tobytes().strip(b"\0 ").decode("ascii")


def normalize(path, output):
    from scipy.io import netcdf_file

    ref = json.loads((root / "data/editions.json").read_text())["v03r09"]
    if sha(path) != ref["archive_sha256"]:
        raise ValueError("wrong legacy archive")
    counts = Counter()
    with (
        tarfile.open(path, "r|gz", bufsize=2**20) as f,
        output.open("x", newline="", encoding="ascii") as out,
    ):
        w = csv.writer(out, lineterminator="\n")
        w.writerow("sid season basin utc name provider wind pressure".split())
        for m in f:
            if not m.name.endswith(".nc"):
                continue
            if not m.isfile() or m.size > 10_000_000:
                raise ValueError("unexpected netCDF member")
            counts["files"] += 1
            with netcdf_file(io.BytesIO(f.extractfile(m).read()), mmap=False) as nc:
                if nc.version != b"v03r09":
                    raise ValueError("edition")
                if nc.track_type != b"main":
                    continue
                counts["main"] += 1
                v = nc.variables
                y = int(v["season"].data)
                if y > 2015:
                    continue
                sid = nc.storm_id.decode()
                if len(sid) != 13 or not sid.isalnum():
                    raise ValueError(sid)
                sources = list(map(unpack, v["source"].data))
                times = list(map(unpack, v["isotime"].data))
                areas = list(map(unpack, v["basin"].data))
                wind = v["wind_from_source"]
                pres = v["pres_from_source"]
                if (
                    (wind.units, pres.units) != (b"kt", b"mb")
                    or wind.shape != pres.shape
                    or wind.shape != (len(times), len(sources))
                ):
                    raise ValueError("netCDF schema")
                for j, source in enumerate(sources):
                    if source not in ALLOWED | REGIONAL:
                        continue
                    if sources.count(source) != 1:
                        counts["ambiguous_columns"] += 1
                        continue
                    provider = source.upper() if source in REGIONAL else source
                    for t, area, a, b in zip(
                        times, areas, wind.data[:, j], pres.data[:, j], strict=True
                    ):
                        x = float(a)
                        p = float(b)
                        if not math.isfinite(x + p):
                            raise ValueError("non-finite intensity")
                        if x <= 0 or (provider == "CMA" and int(x + 0.5) == 17):
                            x = 0
                        if p <= 0:
                            p = 0
                        if not x and not p:
                            continue
                        if (
                            x > 300
                            or p
                            and not 800 <= p <= 1100
                            or area not in {"NA", "EP", "WP", "SI", "NI", "SP", "SA"}
                        ):
                            counts["out_of_scope"] += 1
                            continue
                        if x % 1:
                            counts["fractional_winds"] += 1
                        w.writerow(
                            [
                                sid,
                                y,
                                area,
                                t,
                                "",
                                provider,
                                round(x, 4) if x else "",
                                round(p, 4) if p else "",
                            ]
                        )
                        counts["rows"] += 1
    print(dict(counts))


if __name__ == "__main__":
    normalize(Path(sys.argv[1]), Path(sys.argv[2]))
