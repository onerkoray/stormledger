//! Export original provider observations for the local source reconciliation.
//! Keep track roles and native precision. Never distribute the intermediate.
use super::{bad, coordinate, fields, id, km, original, parse};
use std::{
    collections::HashSet,
    io::{self, BufRead, Write},
};

fn channel(index: usize, agency: &str, year: i32) -> Option<&'static str> {
    match (index, agency, year) {
        (0, "hurdat_atl", 1980..=2024) => Some("ATL"),
        (0, "hurdat_epa", 1980..=2024) => Some("PAC"),
        (3, _, 1985..=2024) => Some("HKO"),
        (6, _, 1987..=2024) => Some("REU"),
        _ => None,
    }
}
fn centi(value: &str, lat: bool) -> io::Result<i32> {
    let x = if lat {
        coordinate(value, -90., 90.)?
    } else {
        coordinate(value, -180., 360.)?
    } * 100.;
    if (x - x.round()).abs() > 1e-6 {
        return Err(bad("unexpected coordinate precision"));
    }
    let v = x.round() as i32;
    Ok(if lat { v } else { v.rem_euclid(36000) })
}
pub fn run(input: impl BufRead, mut out: impl Write) -> io::Result<()> {
    let mut it = input.lines();
    let head = it.next().ok_or_else(|| bad("header"))??;
    let units = it.next().ok_or_else(|| bad("units"))??;
    let h = fields(&head, 174)?;
    let u = fields(&units, 174)?;
    if h.iter().collect::<HashSet<_>>().len() != 174 {
        return Err(bad("duplicate column"));
    }
    let col = |name: &str, unit: &str| -> io::Result<usize> {
        let i = id(&h, name)?;
        if u[i] != unit {
            return Err(bad(name));
        }
        Ok(i)
    };
    let mut ids = Vec::new();
    for (j, k) in [(0, "USA"), (3, "HKO"), (6, "REUNION")] {
        ids.push((
            j,
            col(&format!("{k}_LAT"), "degrees_north")?,
            col(&format!("{k}_LON"), "degrees_east")?,
            col(&format!("{k}_PRES"), "mb")?,
            col(&format!("{k}_WIND"), "kts")?,
        ));
    }
    let (sid, utc, usa, flag, atcf, ty, basin, nature, season) = (
        id(&h, "SID")?,
        id(&h, "ISO_TIME")?,
        id(&h, "USA_AGENCY")?,
        id(&h, "IFLAG")?,
        id(&h, "USA_ATCF_ID")?,
        id(&h, "TRACK_TYPE")?,
        id(&h, "BASIN")?,
        id(&h, "NATURE")?,
        id(&h, "SEASON")?,
    );
    let (tx, tz) = (
        col("TOKYO_LAT", "degrees_north")?,
        col("TOKYO_LON", "degrees_east")?,
    );
    writeln!(out, "feed,utc,code,lat,lon,p,w,sid,season,case_km")?;
    for line in it {
        let line = line?;
        let r = fields(&line, 174)?;
        let t = r[utc];
        let f = r[flag].as_bytes();
        if f.len() != 15 || t.len() != 19 {
            return Err(bad("invalid clock or flags"));
        }
        let y: i32 = parse(&t[..4])?;
        for &(j, a, l, p, w) in &ids {
            let Some(k) = channel(j, r[usa], y) else {
                continue;
            };
            let c = f[j] as char;
            if !original(c) {
                if !matches!(c, '_' | 'I' | 'P') {
                    return Err(bad("unknown flag"));
                }
                continue;
            }
            let code = if j == 0 { r[atcf] } else { "_" };
            if j == 0
                && (code.len() != 8
                    || !code[2..].bytes().all(|b| b.is_ascii_digit())
                    || !matches!((k, &code[..2]), ("ATL", "AL") | ("PAC", "EP" | "CP")))
            {
                return Err(bad("ATCF code"));
            }
            let x = centi(r[a], true)?;
            let z = centi(r[l], false)?;
            let value = |s: &str, lo: i32, hi: i32| -> io::Result<i32> {
                if s.is_empty() {
                    return Ok(-1);
                }
                let v = parse(s)?;
                if !(lo..=hi).contains(&v) {
                    return Err(bad(s));
                }
                Ok(v)
            };
            let pr = value(r[p], 800, 1100)?;
            let wi = value(r[w], 0, 300)?;
            let case = if k == "HKO"
                && r[ty] == "main"
                && r[basin] == "WP"
                && r[nature] == "TS"
                && matches!(f[1], b'O' | b'V' | b'I')
                && (1985..=2024).contains(&parse::<i32>(r[season])?)
            {
                format!(
                    "{:.8}",
                    km(parse(r[a])?, parse(r[l])?, parse(r[tx])?, parse(r[tz])?)
                )
            } else {
                String::new()
            };
            writeln!(
                out,
                "{k},{t},{code},{x},{z},{pr},{wi},{},{},{case}",
                r[sid], r[season]
            )?;
        }
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn feed_bounds() {
        assert_eq!(channel(3, "", 1984), None);
        assert_eq!(channel(3, "", 1985), Some("HKO"));
        assert_eq!(channel(6, "", 1986), None);
        assert_eq!(channel(0, "cphc", 2005), None);
        assert_eq!(channel(0, "hurdat_epa", 2024), Some("PAC"));
        assert_eq!(channel(0, "hurdat_atl", 2025), None);
    }
    #[test]
    fn modulo() {
        assert_eq!(centi("-10.15", false).unwrap(), 34985);
        assert_eq!(centi("-10.15", true).unwrap(), -1015);
        assert!(centi("92", true).is_err());
        assert!(centi("1.234", false).is_err());
    }
}
