//! Study 10. Aggregate a private file by agency diagnostic, UTC year and SID.
//! No claim that a category in the modern file was assigned in real time.
use super::{bad, fields, id, original, parse};
use std::{
    collections::{BTreeMap, HashSet},
    io::{self, BufRead, Write},
};

fn number(x: &str) -> io::Result<i32> {
    if x.is_empty() { Ok(-1) } else { parse(x) }
}
fn mark(k: &str, v: &str) -> io::Result<i32> {
    let (positive, other): (&[&str], &[&str]) = match k {
        "cma" => (&["5", "6"], &["0", "1", "2", "3", "4", "9"]),
        "hko" => (&["ST", "SuperT"], &["LW", "LOW", "TD", "TS", "STS", "T"]),
        "imd" => (&["ESCS"], &["D", "DD", "CS", "SCS", "VSCS", "SuCS", "SUCS"]),
        _ => return Err(bad("unknown category series")),
    };
    if positive.contains(&v) {
        Ok(1)
    } else if other.contains(&v) {
        Ok(0)
    } else {
        Err(bad(format!("unknown {k} label {v}")))
    }
}
fn radii(values: [i32; 4]) -> i32 {
    i32::from(values.iter().any(|x| *x > 0))
}
pub(super) fn each(
    input: impl BufRead,
    latest: bool,
    mut emit: impl FnMut(&'static str, i32, &str, &str, i32),
) -> io::Result<()> {
    let width = if latest { 174 } else { 163 };
    let mut it = input.lines();
    let head = it.next().ok_or_else(|| bad("header"))??;
    let units = it.next().ok_or_else(|| bad("units"))??;
    let h = fields(&head, width)?;
    let u = fields(&units, width)?;
    if h.iter().collect::<HashSet<_>>().len() != width || h.contains(&"KMA_WIND") != latest {
        return Err(bad("duplicate columns"));
    }
    let idx = |k: &str| id(&h, k);
    let unit = |k: &str, s: &str| {
        let j = idx(k)?;
        if u[j] != s {
            return Err(bad(format!("units: {k}")));
        }
        Ok(j)
    };
    let (sid, t, role, nature, flags, agency) = (
        idx("SID")?,
        idx("ISO_TIME")?,
        idx("TRACK_TYPE")?,
        idx("NATURE")?,
        idx("IFLAG")?,
        idx("USA_AGENCY")?,
    );
    let (uw, rmax) = (unit("USA_WIND", "kts")?, unit("USA_RMW", "nmile")?);
    let quad = ["NE", "SE", "SW", "NW"]
        .map(|d| unit(&format!("USA_R34_{d}"), "nmile"))
        .into_iter()
        .collect::<io::Result<Vec<_>>>()?;
    let (tw, tp) = (unit("TOKYO_WIND", "kts")?, unit("TOKYO_PRES", "mb")?);
    let (ci, rw) = (idx("REUNION_CI")?, unit("REUNION_WIND", "kts")?);
    let (bp, bm) = (unit("BOM_PRES", "mb")?, idx("BOM_PRES_METHOD")?);
    let (nw, nc) = (unit("NADI_WIND", "kts")?, idx("NADI_CAT")?);
    let codes = [
        (2, "cma", idx("CMA_CAT")?),
        (3, "hko", idx("HKO_CAT")?),
        (5, "imd", idx("NEWDELHI_GRADE")?),
    ];

    let mut clocks = HashSet::new();
    for line in it {
        let line = line?;
        let r = fields(&line, width)?;
        if r[role] != "main" || r[nature] != "TS" {
            continue;
        }
        if r[t].len() != 19
            || r[flags].len() != (if latest { 15 } else { 14 })
            || r[sid].len() != 13
        {
            return Err(bad("wrong key format"));
        }
        let year: i32 = parse(&r[t][..4])?;
        if !(1980..=2024).contains(&year) {
            continue;
        }
        if !clocks.insert((r[sid].to_owned(), r[t].to_owned())) {
            return Err(bad("duplicate clock"));
        }
        let valid = |j: usize| {
            super::revisions::flag_index(j, latest)
                .is_some_and(|slot| original(r[flags].as_bytes()[slot] as char))
        };
        let mut add = |k: &'static str, v: i32| emit(k, year, r[sid], r[t], v);
        for (j, k, c) in codes {
            if valid(j) && !r[c].is_empty() {
                add(k, mark(k, r[c])?)
            }
        }
        if valid(0)
            && matches!(r[agency], "hurdat_atl" | "hurdat_epa")
            && (34..=300).contains(&number(r[uw])?)
        {
            let atl = r[agency] == "hurdat_atl";
            let mut q = [0; 4];
            for (x, j) in q.iter_mut().zip(&quad) {
                *x = number(r[*j])?
            }
            add(if atl { "atl34" } else { "pac34" }, radii(q));
            add(
                if atl { "atlrmw" } else { "pacrmw" },
                i32::from(number(r[rmax])? > 0),
            );
        }
        if valid(1) && number(r[tw])? == 50 {
            let p = number(r[tp])?;
            if (850..=1050).contains(&p) {
                add("tokyo", p)
            }
        }
        if valid(6) && !r[ci].is_empty() && parse::<f64>(r[ci])? == 4.0 {
            let w = number(r[rw])?;
            if (1..=300).contains(&w) {
                add("reu", w)
            }
        }
        if valid(7) && (850..=1050).contains(&number(r[bp])?) {
            add("bom", i32::from(r[bm] == "6"))
        }
        if valid(8) && (34..=300).contains(&number(r[nw])?) {
            add("nadi", i32::from((1..=5).contains(&number(r[nc])?)))
        }
    }
    Ok(())
}
pub fn run(input: impl BufRead, mut out: impl Write) -> io::Result<()> {
    let mut totals = BTreeMap::new();
    each(input, true, |k, year, sid, _, v| {
        let pair = totals
            .entry((k, year, sid.to_owned()))
            .or_insert((0u32, 0i64));
        pair.0 += 1;
        pair.1 += i64::from(v);
    })?;
    writeln!(out, "series,year,sid,n,total")?;
    for ((k, y, s), (n, v)) in totals {
        writeln!(out, "{k},{y},{s},{n},{v}")?;
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn distinct_labels() {
        assert_eq!(mark("hko", "ST").unwrap(), 1);
        assert_eq!(mark("hko", "STS").unwrap(), 0);
        assert_eq!(mark("imd", "ESCS").unwrap(), 1);
        assert_eq!(mark("cma", "6").unwrap(), 1);
    }
    #[test]
    fn unknown_is_not_zero() {
        assert!(mark("hko", "").is_err());
        assert!(mark("imd", "unknown").is_err());
    }
    #[test]
    fn radius_must_be_positive() {
        assert_eq!(radii([-999, -1, 0, 0]), 0);
        assert_eq!(radii([-1, 0, 5, 0]), 1);
    }
    #[test]
    fn malformed_fails_closed() {
        assert!(run(&b"wrong\nunits\n"[..], Vec::new()).is_err());
    }
}
