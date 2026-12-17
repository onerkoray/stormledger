//! Matched-clock peak builder. Local intermediate data are not distributed.
use super::{BASINS, CHANNELS, bad, fields, id, original, parse};
use std::collections::{BTreeMap, HashSet};
use std::io::{self, BufRead, Write};

#[derive(Default)]
struct Peak {
    speed: i32,
    first: String,
}
impl Peak {
    fn track(&mut self, v: i32, t: &str) {
        if v > self.speed || (v == self.speed && t < self.first.as_str()) {
            self.speed = v;
            self.first = t.to_string();
        }
    }
}
#[derive(Default)]
struct Support {
    n: usize,
    left: Peak,
    right: Peak,
}
impl Support {
    fn push(&mut self, a: i32, b: i32, t: &str) {
        self.left.track(a, t);
        self.right.track(b, t);
        self.n += 1;
    }
}
pub(super) fn value(j: usize, x: &str, flag: char) -> io::Result<Option<i32>> {
    if !matches!(flag, 'O' | 'V' | '_' | 'P' | 'I') {
        return Err(bad("invalid wind flag"));
    }
    if !original(flag) || x.is_empty() {
        return Ok(None);
    }
    let v: i32 = parse(x)?;
    if (j == 9 && v == -1) || (j == 2 && v == 17) || v == 0 {
        return Ok(None);
    }
    if !(1..=300).contains(&v) {
        return Err(bad("wind outside scope"));
    }
    Ok(Some(v))
}
fn samples(d: u32) -> impl Iterator<Item = &'static str> {
    [(0, "all"), (100, "d100"), (200, "d200")]
        .into_iter()
        .filter(move |(limit, _)| d >= *limit)
        .map(|(_, tag)| tag)
}
#[derive(Debug, Default)]
pub struct WindCounts {
    pub eligible: usize,
    pub matched_times: usize,
    pub storms: usize,
    pub comparisons: usize,
    pub groups: usize,
}
pub fn wind(input: impl BufRead, output: impl Write) -> io::Result<WindCounts> {
    wind_with_triples(input, output, io::sink())
}

pub fn wind_with_triples(
    input: impl BufRead,
    output: impl Write,
    triple: impl Write,
) -> io::Result<WindCounts> {
    let mut lines = input.lines();
    let header = lines.next().ok_or_else(|| bad("no header"))??;
    let units = lines.next().ok_or_else(|| bad("no units"))??;
    let h = fields(&header, 174)?;
    let u = fields(&units, 174)?;
    if h.iter().collect::<HashSet<_>>().len() != 174 {
        return Err(bad("repeated columns"));
    }
    let names = [
        "SID",
        "SEASON",
        "BASIN",
        "NAME",
        "ISO_TIME",
        "NATURE",
        "TRACK_TYPE",
        "IFLAG",
        "USA_AGENCY",
        "DIST2LAND",
    ];
    let [
        sid,
        season,
        basin,
        name,
        time,
        nature,
        track,
        flag,
        provider,
        land,
    ] = names
        .map(|s| id(&h, s))
        .into_iter()
        .collect::<io::Result<Vec<_>>>()?
        .try_into()
        .map_err(|_| bad("header"))?;
    if u[land] != "km" {
        return Err(bad("land unit"));
    }
    let mut indices = vec![];
    for c in CHANNELS {
        let i = id(&h, &format!("{c}_WIND"))?;
        if u[i] != "kts" {
            return Err(bad("wind unit"));
        }
        indices.push(i);
    }
    let mut seen = HashSet::new();
    let mut sids = HashSet::new();
    let mut counts = WindCounts::default();
    let mut groups = BTreeMap::new();
    let mut triples = BTreeMap::new();
    for line in lines {
        let row = line?;
        let r = fields(&row, h.len())?;
        let y: u16 = parse(r[season])?;
        if !(1980..=2024).contains(&y) || r[track] != "main" || r[nature] != "TS" {
            continue;
        }
        counts.eligible += 1;
        let (s, b, t, f) = (r[sid], r[basin], r[time], r[flag]);
        if !BASINS.contains(&b)
            || s.len() != 13
            || !s.bytes().all(|v| v.is_ascii_alphanumeric())
            || f.len() != 15
            || t.len() != 19
            || r[name].starts_with(['=', '+', '-', '@'])
            || !seen.insert((s.to_owned(), t.to_owned()))
        {
            return Err(bad("invalid or duplicate wind key"));
        }
        let mut reports = vec![];
        for (j, &i) in indices.iter().enumerate() {
            if let Some(v) = value(j, r[i], f.as_bytes()[j] as char)? {
                let label = if j == 0 { r[provider] } else { CHANNELS[j] };
                if label.is_empty()
                    || !label
                        .bytes()
                        .all(|c| c.is_ascii_alphanumeric() || c == b'_')
                {
                    return Err(bad("invalid provider"));
                }
                reports.push((label, v));
            }
        }
        if reports.len() < 2 {
            continue;
        }
        let d: u32 = parse(r[land])?;
        counts.matched_times += 1;
        sids.insert(s.to_owned());
        let common = b == "WP"
            && ["jtwc_wp", "TOKYO", "HKO"]
                .iter()
                .all(|name| reports.iter().any(|r| &r.0 == name));
        for (j, &(a, x)) in reports.iter().enumerate() {
            for &(z, w) in &reports[j + 1..] {
                counts.comparisons += 1;
                for sample in samples(d) {
                    let key = format!("{sample},{b},{a},{z},{s},{y},{}", r[name]);
                    if common
                        && sample != "all"
                        && ["jtwc_wp", "TOKYO", "HKO"].contains(&a)
                        && ["jtwc_wp", "TOKYO", "HKO"].contains(&z)
                    {
                        let shared: &mut Support = triples.entry(key.clone()).or_default();
                        shared.push(x, w, t);
                    }
                    let g: &mut Support = groups.entry(key).or_default();
                    g.push(x, w, t);
                }
            }
        }
    }
    counts.storms = sids.len();
    counts.groups = groups.len();
    emit(output, groups)?;
    emit(triple, triples)?;
    Ok(counts)
}

fn emit(mut output: impl Write, groups: BTreeMap<String, Support>) -> io::Result<()> {
    writeln!(
        output,
        "sample,basin,left,right,sid,season,name,n,a,b,first_a,first_b"
    )?;
    for (key, g) in groups {
        writeln!(
            output,
            "{key},{},{},{},{},{}",
            g.n, g.left.speed, g.right.speed, g.left.first, g.right.first
        )?;
    }
    output.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn censor() {
        assert_eq!(value(2, "17", 'O').unwrap(), None);
        assert_eq!(value(6, "17", 'V').unwrap(), Some(17));
        assert_eq!(value(9, "-1", 'O').unwrap(), None);
        assert!(value(1, "-1", 'O').is_err());
        assert!(value(1, "301", 'O').is_err())
    }
    #[test]
    fn input_policy() {
        for f in ['P', 'I', '_'] {
            assert_eq!(value(0, "90", f).unwrap(), None)
        }
        assert_eq!(value(0, "", 'O').unwrap(), None);
        assert_eq!(value(0, "100", 'V').unwrap(), Some(100));
        assert!(value(0, "5", 'Z').is_err())
    }
    #[test]
    fn sample_edges() {
        for (d, n) in [(0, 1), (99, 1), (100, 2), (199, 2), (200, 3)] {
            assert_eq!(samples(d).count(), n)
        }
    }
    #[test]
    fn matched_peaks_are_independent() {
        let mut g = Support::default();
        g.push(60, 20, "12");
        g.push(55, 45, "00");
        g.push(60, 44, "06");
        assert_eq!(g.n, 3);
        assert_eq!(g.left.first, "06");
        assert_eq!(g.right.first, "00");
        assert_eq!((g.left.speed, g.right.speed), (60, 45))
    }
}
