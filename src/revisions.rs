//! Explicit version adapters for the two ALL CSV layouts. The intermediate is private.
use super::{BASINS, CHANNELS, bad, fields, id, original, parse};
use std::collections::HashSet;
use std::io::{self, BufRead, Write};

pub(super) fn flag_index(channel: usize, new: bool) -> Option<usize> {
    match (new, channel) {
        (false, 4) => None,
        (false, j) if j > 4 => Some(j - 1),
        _ => Some(channel),
    }
}

fn intensity(raw: &str, channel: usize, wind: bool) -> io::Result<String> {
    if raw.is_empty() {
        return Ok(String::new());
    }
    let n: i32 = parse(raw)?;
    if n == 0 || (wind && ((channel == 2 && n == 17) || (channel == 9 && n == -1))) {
        return Ok(String::new());
    }
    if !(if wind { 1..=300 } else { 800..=1100 }).contains(&n) {
        return Err(bad("out-of-range original intensity"));
    }
    Ok(n.to_string())
}

pub fn normalize(input: impl BufRead, mut output: impl Write, new: bool) -> io::Result<()> {
    let width = if new { 174 } else { 163 };
    let mut lines = input.lines();
    let title = lines.next().ok_or_else(|| bad("header"))??;
    let units = lines.next().ok_or_else(|| bad("units"))??;
    let h = fields(&title, width)?;
    let u = fields(&units, width)?;
    if h.iter().collect::<HashSet<_>>().len() != width || h.contains(&"KMA_WIND") != new {
        return Err(bad("schema mismatch"));
    }
    let [sid, season, time, name, basin, track, flags, usa] = [
        "SID",
        "SEASON",
        "ISO_TIME",
        "NAME",
        "BASIN",
        "TRACK_TYPE",
        "IFLAG",
        "USA_AGENCY",
    ]
    .map(|k| id(&h, k))
    .into_iter()
    .collect::<io::Result<Vec<_>>>()?
    .try_into()
    .map_err(|_| bad("schema"))?;
    let mut cols = vec![];
    for (j, c) in CHANNELS.iter().enumerate() {
        if let Some(slot) = flag_index(j, new) {
            let a = id(&h, &format!("{c}_WIND"))?;
            let b = id(&h, &format!("{c}_PRES"))?;
            if (u[a], u[b]) != ("kts", "mb") {
                return Err(bad("units"));
            }
            cols.push((j, slot, a, b));
        }
    }
    writeln!(output, "sid,season,basin,utc,name,provider,wind,pressure")?;
    let mut n = 0;
    for line in lines {
        let s = line?;
        let r = fields(&s, width)?;
        let year: u16 = parse(r[season])?;
        if r[track] != "main" || year > 2023 {
            continue;
        }
        let (key, t, f, area, storm) = (r[sid], r[time], r[flags].as_bytes(), r[basin], r[name]);
        if key.len() != 13
            || !key.bytes().all(|v| v.is_ascii_alphanumeric())
            || !BASINS.contains(&area)
            || t.len() != 19
            || f.len() != 14 + usize::from(new)
            || storm.starts_with(['=', '+', '-', '@'])
        {
            return Err(bad(&format!("malformed row at {key} {t}")));
        }
        for &(j, slot, a, b) in &cols {
            let flag = f[slot] as char;
            if !matches!(flag, 'O' | 'V' | 'I' | '_' | 'P') {
                return Err(bad("unknown flag"));
            }
            if !original(flag) {
                continue;
            }
            let wind = intensity(r[a], j, true)?;
            let pres = intensity(r[b], j, false)?;
            if wind.is_empty() && pres.is_empty() {
                continue;
            }
            let provider = if j == 0 { r[usa] } else { CHANNELS[j] };
            if provider.is_empty()
                || !provider
                    .bytes()
                    .all(|v| v.is_ascii_alphanumeric() || v == b'_')
            {
                return Err(bad("invalid reporting source"));
            }
            writeln!(
                output,
                "{key},{year},{area},{t},{storm},{provider},{wind},{pres}"
            )?;
            n += 1;
        }
    }
    if n == 0 {
        return Err(bad("empty observation file"));
    }
    output.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn kma_shift() {
        assert_eq!(flag_index(4, false), None);
        assert_eq!(flag_index(4, true), Some(4));
        for j in 5..10 {
            assert_eq!(flag_index(j, false), Some(j - 1));
            assert_eq!(flag_index(j, true), Some(j))
        }
    }
    #[test]
    fn source_specific_placeholders() {
        assert_eq!(intensity("17", 2, true).unwrap(), "");
        assert_eq!(intensity("17", 1, true).unwrap(), "17");
        assert_eq!(intensity("-1", 9, true).unwrap(), "");
        assert!(intensity("-1", 9, false).is_err());
        assert!(intensity("1000", 0, true).is_err())
    }
}
