//! Common-clock spatial comparisons. Local output retains no individual tracks.
use super::{BASINS, CHANNELS, bad, coordinate, fields, id, km, original, parse};
use std::{
    collections::{HashMap, HashSet},
    io::{self, BufRead, Write},
};

fn clock(t: &str) -> io::Result<i64> {
    if t.len() != 19
        || !t.bytes().zip(b"0000-00-00 00:00:00").all(|(a, &b)| {
            if b == b'0' {
                a.is_ascii_digit()
            } else {
                a == b
            }
        })
    {
        return Err(bad("invalid UTC"));
    }
    let y: i64 = parse(&t[..4])?;
    let m: usize = parse(&t[5..7])?;
    let d: i64 = parse(&t[8..10])?;
    let h: i64 = parse(&t[11..13])?;
    let min: i64 = parse(&t[14..16])?;
    let s: i64 = parse(&t[17..])?;
    let months = [
        31,
        28 + i64::from(y % 4 == 0 && (y % 100 != 0 || y % 400 == 0)),
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ];
    if !(1900..=2100).contains(&y)
        || !(1..=12).contains(&m)
        || !(1..=months[m - 1]).contains(&d)
        || h > 23
        || min > 59
        || s > 59
    {
        return Err(bad("invalid date"));
    }
    let a = y - 1;
    let days = 365 * a + a / 4 - a / 100 + a / 400 + months[..m - 1].iter().sum::<i64>() + d;
    Ok(((days * 24 + h) * 60 + min) * 60 + s)
}
fn diff(a: Option<i32>, b: Option<i32>) -> String {
    a.zip(b)
        .map(|(x, y)| (x - y).to_string())
        .unwrap_or_default()
}
fn ten(j: usize) -> bool {
    matches!(j, 1 | 3 | 4 | 6..=9)
}
fn pressure(x: &str, flag: char) -> io::Result<Option<i32>> {
    if !original(flag) || x.is_empty() {
        return Ok(None);
    }
    let p = parse(x)?;
    if !(850..=1050).contains(&p) {
        return Err(bad("invalid pressure"));
    }
    Ok(Some(p))
}
pub fn run(input: impl BufRead, mut out: impl Write) -> io::Result<()> {
    let mut lines = input.lines();
    let head = lines.next().ok_or_else(|| bad("header"))??;
    let units = lines.next().ok_or_else(|| bad("units"))??;
    let h = fields(&head, 174)?;
    let u = fields(&units, h.len())?;
    if h.iter().collect::<HashSet<_>>().len() != h.len() {
        return Err(bad("duplicate columns"));
    }
    let col = |k: &str, unit: &str| -> io::Result<usize> {
        let i = id(&h, k)?;
        if u[i] != unit {
            return Err(bad(format!("units for {k}")));
        }
        Ok(i)
    };
    let lat = col("LAT", "degrees_north")?;
    let lon = col("LON", "degrees_east")?;
    let mut idx = Vec::new();
    for ch in CHANNELS {
        idx.push((
            col(&format!("{ch}_LAT"), "degrees_north")?,
            col(&format!("{ch}_LON"), "degrees_east")?,
            col(&format!("{ch}_PRES"), "mb")?,
            col(&format!("{ch}_WIND"), "kts")?,
        ));
    }
    let [sid, season, basin, time, nature, track, flag, usa] = [
        "SID",
        "SEASON",
        "BASIN",
        "ISO_TIME",
        "NATURE",
        "TRACK_TYPE",
        "IFLAG",
        "USA_AGENCY",
    ]
    .map(|k| id(&h, k));
    let (sid, season, basin, time, nature, track, flag, usa) =
        (sid?, season?, basin?, time?, nature?, track?, flag?, usa?);
    let mut seen = HashSet::new();
    let mut last = String::new();
    let mut previous = 0;
    let mut history = HashMap::<(i64, String, String, String), [f64; 4]>::new();
    writeln!(
        out,
        "sid,season,basin,utc,lat,lon,left,right,position,pressure,wind,motion"
    )?;
    for line in lines {
        let line = line?;
        let r = fields(&line, h.len())?;
        let y: u16 = parse(r[season])?;
        if !(1980..=2024).contains(&y) || r[track] != "main" || r[nature] != "TS" {
            continue;
        }
        let (s, b, t, f) = (r[sid], r[basin], r[time], r[flag]);
        let now = clock(t)?;
        if s.len() != 13
            || !s.bytes().all(|c| c.is_ascii_alphanumeric())
            || !BASINS.contains(&b)
            || f.len() != 15
        {
            return Err(bad("invalid row"));
        }
        if last != s {
            if !seen.insert(s.to_owned()) {
                return Err(bad("non-contiguous storm"));
            }
            last = s.to_string();
            history.clear();
        } else if now <= previous {
            return Err(bad("out of order or duplicate UTC"));
        }
        previous = now;
        let x = coordinate(r[lat], -90., 90.)?;
        let z = coordinate(r[lon], -180., 360.)?;
        let mut reports = Vec::new();
        for (j, &(a, o, p, w)) in idx.iter().enumerate() {
            let code = f.as_bytes()[j] as char;
            let speed = super::wind::value(j, r[w], code)?;
            if !original(code) && code != 'I' {
                continue;
            }
            let src = if j == 0 { r[usa] } else { CHANNELS[j] };
            if src.is_empty() || !src.bytes().all(|c| c.is_ascii_alphanumeric() || c == b'_') {
                return Err(bad(format!("invalid provider {s} {t} {src}")));
            }
            let a = coordinate(r[a], -90., 90.)?;
            let o = coordinate(r[o], -180., 360.)?;
            reports.push((src, a, o, pressure(r[p], code)?, speed.filter(|_| ten(j))));
        }
        for (i, &(left, la, lo, lp, lw)) in reports.iter().enumerate() {
            for &(right, ra, ro, rp, rw) in &reports[i + 1..] {
                let mut key = (now - 86400, b.to_owned(), left.to_owned(), right.to_owned());
                let motion = history
                    .get(&key)
                    .map(|&[a, o, c, d]| format!("{:.8}", km(a, o, la, lo) - km(c, d, ra, ro)))
                    .unwrap_or_default();
                key.0 = now;
                history.insert(key, [la, lo, ra, ro]);
                writeln!(
                    out,
                    "{s},{y},{b},{t},{x},{z},{left},{right},{:.8},{},{},{motion}",
                    km(la, lo, ra, ro),
                    diff(lp, rp),
                    diff(lw, rw)
                )?;
            }
        }
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn leap() {
        assert_eq!(
            clock("2000-03-01 01:00:00").unwrap() - clock("2000-02-29 01:00:00").unwrap(),
            86400
        );
        assert!(clock("1900-02-29 00:00:00").is_err());
        assert!(clock("2012-01-01 24:00:00").is_err());
    }
    #[test]
    fn flags() {
        assert_eq!(pressure("953", 'I').unwrap(), None);
        assert_eq!(pressure("953", 'V').unwrap(), Some(953));
        assert!(pressure("600", 'O').is_err());
        assert_eq!(diff(None, Some(30)), "");
        assert_eq!(diff(Some(30), Some(31)), "-1");
    }
    #[test]
    fn conventions() {
        assert_eq!(
            (0..10)
                .filter(|&j| ten(j))
                .map(|j| CHANNELS[j])
                .collect::<Vec<_>>(),
            [
                "TOKYO",
                "HKO",
                "KMA",
                "REUNION",
                "BOM",
                "NADI",
                "WELLINGTON"
            ]
        );
    }
}
