//! Narrow, fail-closed reader for the NOAA since1980 unquoted CSV profile.
//! No resampling or nearest-neighbour matching. Each row is one common clock.
use std::{
    collections::{BTreeMap, HashSet},
    io::{self, BufRead, Write},
};
const CHANNELS: [&str; 10] = [
    "USA",
    "TOKYO",
    "CMA",
    "HKO",
    "KMA",
    "NEWDELHI",
    "REUNION",
    "BOM",
    "NADI",
    "WELLINGTON",
];
const BASINS: [&str; 7] = ["WP", "SI", "NI", "SP", "EP", "NA", "SA"];
pub const HEADER: &str =
    "sid,season,basin,name,utc,left,right,delta_hpa,km,flags,usa_source,split_950";
fn bad(msg: impl Into<String>) -> io::Error {
    io::Error::new(io::ErrorKind::InvalidData, msg.into())
}
fn parse<T: std::str::FromStr>(s: &str) -> io::Result<T> {
    s.parse().map_err(|_| bad(format!("invalid number {s:?}")))
}
fn fields(line: &str, n: usize) -> io::Result<Vec<&str>> {
    if !line.is_ascii() || line.contains('"') {
        return Err(bad("unexpected encoding or CSV quoting"));
    }
    let v: Vec<_> = line.split(',').map(str::trim).collect();
    if v.len() != n {
        return Err(bad(format!("expected {n} columns, found {}", v.len())));
    }
    Ok(v)
}
#[derive(Debug, Clone, Copy)]
struct Report<'a> {
    channel: &'a str,
    p: i32,
    lat: f64,
    lon: f64,
    flag: char,
    source: &'a str,
}
fn coordinate(x: &str, lo: f64, hi: f64) -> io::Result<f64> {
    let v = parse(x)?;
    if !(lo..=hi).contains(&v) {
        return Err(bad("invalid coordinate"));
    }
    Ok(v)
}
/// Great-circle separation on a sphere of mean radius 6371.0088 km.
pub fn km(a: f64, b: f64, c: f64, d: f64) -> f64 {
    let h = ((a - c).to_radians() / 2.).sin().powi(2)
        + a.to_radians().cos() * c.to_radians().cos() * ((b - d).to_radians() / 2.).sin().powi(2);
    12742.0176 * h.clamp(0., 1.).sqrt().asin()
}
fn original(f: char) -> bool {
    matches!(f, 'O' | 'V')
}
fn split(a: i32, b: i32) -> bool {
    (a <= 950) != (b <= 950)
}
#[derive(Default)]
struct Coverage {
    n: usize,
    one: usize,
    paired: usize,
    sids: HashSet<String>,
    matched: HashSet<String>,
    counts: [usize; 10],
}
#[derive(Default, Debug)]
pub struct Counts {
    pub lines: usize,
    pub eligible: usize,
    pub matched: usize,
    pub pairs: usize,
    pub storms: usize,
    pub paired_storms: usize,
}
fn id(headers: &[&str], key: &str) -> io::Result<usize> {
    headers
        .iter()
        .position(|&h| h == key)
        .ok_or_else(|| bad(format!("missing field {key}")))
}
pub fn run(
    input: impl BufRead,
    mut pairs: impl Write,
    mut coverage: impl Write,
) -> io::Result<Counts> {
    let mut lines = input.lines();
    let head = lines.next().ok_or_else(|| bad("missing header"))??;
    let units = lines.next().ok_or_else(|| bad("missing units"))??;
    let h = fields(&head, 174)?;
    let u = fields(&units, h.len())?;
    if h.iter().collect::<HashSet<_>>().len() != h.len() {
        return Err(bad("duplicate columns"));
    }
    let mut idx = Vec::new();
    for name in CHANNELS {
        let p = id(&h, &format!("{name}_PRES"))?;
        let lat = id(&h, &format!("{name}_LAT"))?;
        let lon = id(&h, &format!("{name}_LON"))?;
        if u[p] != "mb" || u[lat] != "degrees_north" || u[lon] != "degrees_east" {
            return Err(bad(format!("unexpected units for {name}")));
        }
        idx.push((p, lat, lon));
    }
    let [sid, season, basin, name, time, nature, track, flag, us] = [
        "SID",
        "SEASON",
        "BASIN",
        "NAME",
        "ISO_TIME",
        "NATURE",
        "TRACK_TYPE",
        "IFLAG",
        "USA_AGENCY",
    ]
    .map(|k| id(&h, k));
    let (sid, season, basin, name, time, nature, track, flag, us) = (
        sid?, season?, basin?, name?, time?, nature?, track?, flag?, us?,
    );
    let mut seen = HashSet::new();
    let mut stats = Counts::default();
    let mut storms = HashSet::new();
    let mut matched = HashSet::new();
    let mut groups: BTreeMap<(u16, String), Coverage> = BTreeMap::new();
    writeln!(pairs, "{HEADER}")?;
    for line in lines {
        let line = line?;
        stats.lines += 1;
        let row = fields(&line, h.len())?;
        let year: u16 = parse(row[season])?;
        if !(1980..=2024).contains(&year) || row[track] != "main" || row[nature] != "TS" {
            continue;
        }
        let (s, b, t, f) = (row[sid], row[basin], row[time], row[flag]);
        if s.len() != 13
            || !s.bytes().all(|x| x.is_ascii_alphanumeric())
            || !BASINS.contains(&b)
            || t.len() != 19
            || !t.bytes().zip(b"0000-00-00 00:00:00").all(|(x, &v)| {
                if v == b'0' {
                    x.is_ascii_digit()
                } else {
                    x == v
                }
            })
            || f.len() != 15
            || !row[name]
                .bytes()
                .all(|v| v.is_ascii_alphanumeric() || b" -:.'()/".contains(&v))
            || row[name].starts_with('-')
        {
            return Err(bad(format!(
                "unexpected key or name at {} {s} {b} {t} {}",
                stats.lines + 2,
                row[name]
            )));
        }
        if !seen.insert((s.to_string(), t.to_string())) {
            return Err(bad("duplicate storm time"));
        }
        stats.eligible += 1;
        storms.insert(s.to_string());
        let g = groups.entry((year, b.into())).or_default();
        g.n += 1;
        g.sids.insert(s.into());
        let mut reports = Vec::with_capacity(10);
        for (j, &(p, x, y)) in idx.iter().enumerate() {
            let code = f.as_bytes()[j] as char;
            if !matches!(code, 'O' | 'V' | '_' | 'P' | 'I') {
                return Err(bad(format!("unknown IFLAG {f}")));
            }
            if !original(code) || row[p].is_empty() {
                continue;
            }
            let p = parse(row[p])?;
            if !(850..=1050).contains(&p) {
                return Err(bad("pressure outside audit bounds"));
            }
            let source = if j == 0 { row[us] } else { "" };
            if j == 0
                && (source.is_empty()
                    || !source
                        .bytes()
                        .all(|c| c.is_ascii_alphanumeric() || c == b'_'))
            {
                return Err(bad("unidentified USA source"));
            }
            reports.push(Report {
                channel: CHANNELS[j],
                p,
                lat: coordinate(row[x], -90., 90.)?,
                lon: coordinate(row[y], -180., 360.)?,
                flag: code,
                source,
            });
            g.counts[j] += 1;
        }
        if reports.len() == 1 {
            g.one += 1;
        }
        if reports.len() < 2 {
            continue;
        }
        stats.matched += 1;
        matched.insert(s.to_string());
        g.matched.insert(s.into());
        g.paired += 1;
        for (i, a) in reports.iter().enumerate() {
            for z in &reports[i + 1..] {
                let dist = km(a.lat, a.lon, z.lat, z.lon);
                writeln!(
                    pairs,
                    "{s},{year},{b},{},{t},{},{},{},{dist:.3},{}{},{},{}",
                    row[name],
                    a.channel,
                    z.channel,
                    a.p - z.p,
                    a.flag,
                    z.flag,
                    a.source,
                    u8::from(split(a.p, z.p))
                )?;
                stats.pairs += 1;
            }
        }
    }
    stats.storms = storms.len();
    stats.paired_storms = matched.len();
    writeln!(
        coverage,
        "season,basin,storms,paired_storms,times,zero,one,paired_times,{}",
        CHANNELS.join(",")
    )?;
    for ((year, b), c) in groups {
        write!(
            coverage,
            "{year},{b},{},{},{},{},{},{}",
            c.sids.len(),
            c.matched.len(),
            c.n,
            c.n - c.one - c.paired,
            c.one,
            c.paired
        )?;
        for n in c.counts {
            write!(coverage, ",{n}")?
        }
        writeln!(coverage)?;
    }
    pairs.flush()?;
    coverage.flush()?;
    Ok(stats)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn flags() {
        assert!(original('O') && original('V'));
        for c in ['I', 'P', '_'] {
            assert!(!original(c))
        }
    }
    #[test]
    fn boundary() {
        assert!(split(950, 951));
        assert!(!split(950, 945));
        assert!(!split(951, 951));
    }
    #[test]
    fn dateline() {
        assert!((km(0., 179., 0., -179.) - 222.39016).abs() < 0.0001)
    }
    #[test]
    fn distances() {
        assert_eq!(km(3., 4., 3., 4.), 0.);
        assert!((km(0., 0., 0., 180.) - 20015.11444).abs() < 0.0001);
        assert!(km(89., 0., 89., 180.) < 223.)
    }
    #[test]
    fn fail_closed() {
        assert!(fields("x,\"test\"", 2).is_err());
        assert!(fields("x,y", 3).is_err());
        assert!(coordinate("NaN", -90., 90.).is_err());
        assert!(id(&["A"], "B").is_err());
    }
}
pub mod atlas;
pub mod breaks;
pub mod channels;
pub mod identity;
pub mod regimes;
pub mod reliability;
pub mod revisions;
pub mod wind;
