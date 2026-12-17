//! Study 12. Match eligibility and diagnostic values separately, on exact SID and UTC.
use super::regimes::each;
use std::{
    collections::{BTreeMap, HashMap},
    io::{self, BufRead, Write},
};

#[derive(Default, Debug, PartialEq)]
struct Ledger {
    shared: u32,
    changed: u32,
    old_only: u32,
    new_only: u32,
    old_sum: i64,
    new_sum: i64,
    signed: i64,
    absolute: i64,
}
impl Ledger {
    fn update(&mut self, old: Option<i32>, new: Option<i32>) {
        if let Some(x) = old {
            self.old_sum += i64::from(x)
        }
        if let Some(y) = new {
            self.new_sum += i64::from(y)
        }
        match (old, new) {
            (Some(x), Some(y)) => {
                let d = i64::from(y) - i64::from(x);
                self.shared += 1;
                self.changed += u32::from(x != y);
                self.signed += d;
                self.absolute += d.abs();
            }
            (Some(_), None) => self.old_only += 1,
            (None, Some(_)) => self.new_only += 1,
            (None, None) => (),
        }
    }
}
pub fn run(old: impl BufRead, new: impl BufRead, mut out: impl Write) -> io::Result<()> {
    let mut earlier = HashMap::new();
    let mut counts = BTreeMap::<(&'static str, i32), Ledger>::new();
    each(old, false, |k, y, s, t, v| {
        if y <= 2022 {
            earlier.insert((k, y, s.to_owned(), t.to_owned()), v);
        }
    })?;
    each(new, true, |k, y, s, t, v| {
        if y <= 2022 {
            let prev = earlier.remove(&(k, y, s.to_owned(), t.to_owned()));
            counts.entry((k, y)).or_default().update(prev, Some(v));
        }
    })?;
    for ((k, y, _, _), x) in earlier {
        counts.entry((k, y)).or_default().update(Some(x), None)
    }
    writeln!(
        out,
        "series,year,shared,changed,old_only,new_only,old_sum,new_sum,signed,absolute"
    )?;
    for ((k, y), r) in counts {
        writeln!(
            out,
            "{k},{y},{},{},{},{},{},{},{},{}",
            r.shared, r.changed, r.old_only, r.new_only, r.old_sum, r.new_sum, r.signed, r.absolute
        )?;
    }
    out.flush()
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn zeros_are_observations() {
        let mut a = Ledger::default();
        a.update(Some(0), Some(0));
        a.update(Some(0), Some(1));
        assert_eq!((a.shared, a.changed, a.signed), (2, 1, 1));
    }
    #[test]
    fn one_sided_is_not_changed() {
        let mut a = Ledger::default();
        a.update(None, Some(50));
        a.update(Some(970), None);
        assert_eq!(
            (
                a.shared, a.changed, a.old_only, a.new_only, a.absolute, a.old_sum, a.new_sum
            ),
            (0, 0, 1, 1, 0, 970, 50)
        );
    }
    #[test]
    fn cancellation() {
        let mut a = Ledger::default();
        a.update(Some(35), Some(40));
        a.update(Some(45), Some(40));
        assert_eq!((a.changed, a.signed, a.absolute), (2, 0, 10));
    }
    #[test]
    fn legacy_flags_shift_after_hong_kong() {
        let slot = super::super::revisions::flag_index;
        assert_eq!(slot(3, false), Some(3));
        assert_eq!(slot(4, false), None);
        assert_eq!(slot(7, false), Some(6));
        assert_eq!(slot(7, true), Some(7));
    }
    #[test]
    fn reject_wrong_header() {
        assert!(run(&b"a\n1\n"[..], &b"a\n1\n"[..], Vec::new()).is_err())
    }
}
