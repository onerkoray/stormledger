//! Independent rank scan over the published annual sufficient statistics.
//! No event dates, fitted parameters or rank library enter this calculation.
use super::{bad, fields, parse};
use std::{
    collections::BTreeMap,
    io::{self, BufRead, Write},
};

const HEADER: &str = "series,year,storm_years,reports,total,sum_means";
type Series = BTreeMap<i32, Option<(i64, i64)>>;
fn longest(s: &Series) -> Vec<(i32, i64, i64)> {
    let mut best = Vec::new();
    let mut current = Vec::new();
    for (&y, &v) in s {
        if let Some((a, b)) = v {
            current.push((y, a, b));
            if current.len() > best.len() {
                best.clone_from(&current)
            }
        } else {
            current.clear()
        }
    }
    best
}
fn u(x: &[i64], cut: usize) -> i32 {
    x[..cut]
        .iter()
        .flat_map(|a| {
            x[cut..].iter().map(move |b| match a.cmp(b) {
                std::cmp::Ordering::Greater => 1,
                std::cmp::Ordering::Less => -1,
                std::cmp::Ordering::Equal => 0,
            })
        })
        .sum()
}
fn tick(x: f64) -> io::Result<i64> {
    if !x.is_finite() || !(0.0..=1050.0).contains(&x) {
        return Err(bad("invalid annual value"));
    }
    Ok((x * 1e6).round_ties_even() as i64)
}
pub fn run(input: impl BufRead, mut out: impl Write) -> io::Result<()> {
    let mut lines = input.lines();
    if lines.next().transpose()?.as_deref() != Some(HEADER) {
        return Err(bad("annual schema"));
    }
    let mut groups = BTreeMap::<String, Series>::new();
    for line in lines {
        let line = line?;
        let r = fields(&line, 6)?;
        let scale = match r[0] {
            "reu" | "tokyo" => 1.0,
            "atl34" | "atlrmw" | "pac34" | "pacrmw" | "hko" | "cma" | "imd" | "bom" | "nadi" => {
                100.0
            }
            _ => return Err(bad("series")),
        };
        let year: i32 = parse(r[1])?;
        let m: u32 = parse(r[2])?;
        let n: u32 = parse(r[3])?;
        let t: u32 = parse(r[4])?;
        let s: f64 = parse(r[5])?;
        if !(1980..=2024).contains(&year)
            || m > n
            || (m == 0) != (n == 0)
            || !s.is_finite()
            || s < 0.0
        {
            return Err(bad("support"));
        }
        let v = if n == 0 {
            if t != 0 || s != 0.0 {
                return Err(bad("nonzero empty year"));
            }
            None
        } else {
            Some((
                tick(s * scale / f64::from(m))?,
                tick(f64::from(t) * scale / f64::from(n))?,
            ))
        };
        if groups
            .entry(r[0].to_owned())
            .or_default()
            .insert(year, v)
            .is_some()
        {
            return Err(bad("duplicate series-year"));
        }
    }
    if groups.len() != 11 {
        return Err(bad("incomplete series set"));
    }
    writeln!(out, "series,weight,year,u")?;
    for (key, data) in groups {
        if data.len() != 45 {
            return Err(bad("incomplete annual grid"));
        }
        let a = longest(&data);
        if a.len() < 18 {
            return Err(bad("insufficient continuous support"));
        }
        for w in ["storm", "report"] {
            let x: Vec<i64> = a
                .iter()
                .map(|v| if w == "storm" { v.1 } else { v.2 })
                .collect();
            for i in 6..=a.len() - 6 {
                writeln!(out, "{key},{w},{},{}", a[i].0, u(&x, i))?;
            }
        }
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn tied_pairs() {
        assert_eq!(u(&[2, 2, 2, 3], 2), -2);
        assert_eq!(u(&[4, 4, 4], 1), 0);
    }
    #[test]
    fn falling_step() {
        assert_eq!(u(&[3, 3, 3, 1, 1], 3), 6);
    }
    #[test]
    fn earlier_run_wins() {
        let s = Series::from([(1, Some((1, 1))), (2, None), (3, Some((2, 2)))]);
        assert_eq!(longest(&s), vec![(1, 1, 1)]);
    }
    #[test]
    fn invalid_values() {
        assert!(tick(f64::NAN).is_err());
        assert!(tick(-0.5).is_err());
    }
    #[test]
    fn bad_schema() {
        assert!(run(&b"x,y\n"[..], Vec::new()).is_err());
    }
}
