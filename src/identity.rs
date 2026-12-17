//! Pair every simultaneous main-track position, without using intensity or names.
use super::{bad, fields, id, km, parse};
use std::{
    collections::{BTreeMap as Map, BTreeSet as Set},
    io::{self, BufRead, Write},
};
#[derive(Default)]
struct Track {
    points: usize,
    codes: Set<String>,
    seasons: Set<u16>,
    names: Set<String>,
    areas: Set<String>,
}
struct Point {
    sid: String,
    lat: f64,
    lon: f64,
    nature: String,
}
#[derive(Default)]
struct Index {
    times: Map<String, Vec<Point>>,
    tracks: Map<String, Track>,
    roles: Map<String, Set<String>>,
}
fn index(input: impl BufRead, width: usize) -> io::Result<Index> {
    let mut ix = Index::default();
    let mut lines = input.lines();
    let head = lines.next().ok_or_else(|| bad("header"))??;
    let units = lines.next().ok_or_else(|| bad("units"))??;
    let h = fields(&head, width)?;
    let u = fields(&units, width)?;
    let [sid, season, time, kind, lat, lon, atcf, basin, name, nature] = [
        "SID",
        "SEASON",
        "ISO_TIME",
        "TRACK_TYPE",
        "LAT",
        "LON",
        "USA_ATCF_ID",
        "BASIN",
        "NAME",
        "NATURE",
    ]
    .map(|k| id(&h, k))
    .into_iter()
    .collect::<io::Result<Vec<_>>>()?
    .try_into()
    .map_err(|_| bad("columns"))?;
    if u[lat] != "degrees_north" || u[lon] != "degrees_east" {
        return Err(bad("units"));
    }
    for line in lines {
        let row = line?;
        let r = fields(&row, width)?;
        let y: u16 = parse(r[season])?;
        if !(1851..=2022).contains(&y) {
            continue;
        }
        ix.roles
            .entry(r[sid].to_owned())
            .or_default()
            .insert(r[kind].to_owned());
        if r[kind] != "main" {
            continue;
        }
        let (key, t) = (r[sid], r[time]);
        if key.len() != 13
            || !key.bytes().all(|x| x.is_ascii_alphanumeric())
            || t.len() != 19
            || r[name].starts_with(['=', '+', '@', '-'])
        {
            return Err(bad("invalid record"));
        }
        let tr = ix.tracks.entry(key.to_owned()).or_default();
        tr.seasons.insert(y);
        tr.areas.insert(r[basin].to_owned());
        if !r[name].is_empty() {
            tr.names.insert(r[name].to_owned());
        }
        let c = r[atcf];
        if c.len() == 8
            && c[..2].bytes().all(|x| x.is_ascii_uppercase())
            && c[2..].bytes().all(|x| x.is_ascii_digit())
        {
            tr.codes.insert(c.to_string());
        }
        if !matches!(&t[11..], "00:00:00" | "06:00:00" | "12:00:00" | "18:00:00") {
            continue;
        }
        let (a, b) = (parse(r[lat])?, parse(r[lon])?);
        if !(-90.0..=90.0).contains(&a) || !(-180.0..=360.0).contains(&b) {
            return Err(bad("position"));
        }
        let points = ix.times.entry(t.to_owned()).or_default();
        if points.iter().any(|p| p.sid == key) {
            return Err(bad("duplicate position"));
        }
        points.push(Point {
            sid: key.to_owned(),
            lat: a,
            lon: if b > 180. { b - 360. } else { b },
            nature: r[nature].to_owned(),
        });
        tr.points += 1;
    }
    Ok(ix)
}
fn relation(a: &Track, b: &Track) -> &'static str {
    if a.codes.is_empty() || b.codes.is_empty() {
        "missing"
    } else if a.codes == b.codes && a.codes.len() == 1 {
        "same"
    } else if a.codes.is_disjoint(&b.codes) {
        "conflict"
    } else {
        "partial"
    }
}
fn quantiles(v: &mut [f64]) -> (f64, f64) {
    v.sort_unstable_by(f64::total_cmp);
    let n = v.len();
    (
        (v[(n - 1) / 2] + v[n / 2]) / 2.,
        v[(9 * n).div_ceil(10) - 1],
    )
}
fn join(s: &Set<String>) -> String {
    s.iter().cloned().collect::<Vec<_>>().join("|")
}
#[derive(Default)]
struct Pair {
    d: Vec<f64>,
    first: String,
    last: String,
    nature: usize,
}
pub fn run(
    a: impl BufRead,
    b: impl BufRead,
    mut inventory: impl Write,
    mut edges: impl Write,
) -> io::Result<()> {
    let x = index(a, 163)?;
    let y = index(b, 174)?;
    writeln!(
        inventory,
        "side,sid,season,basins,name,points,codes,other_role"
    )?;
    for (side, set, other) in [
        ("earlier", &x.tracks, &y.roles),
        ("later", &y.tracks, &x.roles),
    ] {
        for (sid, t) in set {
            if t.seasons.len() != 1 {
                return Err(bad("ambiguous season"));
            }
            writeln!(
                inventory,
                "{side},{sid},{},{},{},{},{},{}",
                t.seasons.first().unwrap(),
                join(&t.areas),
                join(&t.names),
                t.points,
                join(&t.codes),
                other.get(sid).map(join).unwrap_or_default()
            )?;
        }
    }
    let mut pairs = Map::<(&str, &str), Pair>::new();
    for (time, rows) in &x.times {
        let Some(others) = y.times.get(time) else {
            continue;
        };
        for l in rows {
            for r in others {
                let p = pairs.entry((&l.sid, &r.sid)).or_default();
                if p.d.is_empty() {
                    p.first = time.clone()
                }
                p.last.clone_from(time);
                p.nature += usize::from(l.nature != r.nature);
                p.d.push(km(l.lat, l.lon, r.lat, r.lon));
            }
        }
    }
    writeln!(
        edges,
        "old_sid,new_sid,common,median_km,p90_km,first,last,nature_changes,atcf"
    )?;
    for ((l, r), mut p) in pairs {
        let (m, q) = quantiles(&mut p.d);
        writeln!(
            edges,
            "{l},{r},{},{m:.4},{q:.4},{},{},{},{}",
            p.d.len(),
            p.first,
            p.last,
            p.nature,
            relation(&x.tracks[l], &y.tracks[r])
        )?;
    }
    edges.flush()?;
    inventory.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn evidence() {
        let mut l = Track::default();
        let mut r = Track::default();
        assert_eq!(relation(&l, &r), "missing");
        l.codes.insert("IO012018".into());
        r.codes.insert("IO022018".into());
        assert_eq!(relation(&l, &r), "conflict");
        l.codes.insert("IO022018".into());
        assert_eq!(relation(&l, &r), "partial");
    }
    #[test]
    fn ranks() {
        assert_eq!(quantiles(&mut [4., 1., 3., 2.]), (2.5, 4.));
        assert_eq!(quantiles(&mut [8., 1., 5.]), (5., 8.));
        assert_eq!(quantiles(&mut [0.]), (0., 0.))
    }
    #[test]
    fn date_line() {
        assert!(km(10., 179.95, 10., -179.95) < 12.)
    }
}
