//! Synthetic contract rows. No provider records.
use stormledger::run;
fn source(rows: &[(&str, &str, &str, &str, &str)]) -> String {
    let mut header: Vec<_> = "SID SEASON BASIN NAME ISO_TIME NATURE TRACK_TYPE IFLAG USA_AGENCY"
        .split_whitespace()
        .map(str::to_owned)
        .collect();
    let mut units = vec![""; 9];
    for n in "USA TOKYO CMA HKO KMA NEWDELHI REUNION BOM NADI WELLINGTON".split_whitespace() {
        for (k, u) in [
            ("PRES", "mb"),
            ("LAT", "degrees_north"),
            ("LON", "degrees_east"),
        ] {
            header.push(format!("{n}_{k}"));
            units.push(u);
        }
    }
    while header.len() < 174 {
        header.push(format!("dummy_{}", header.len()));
        units.push("");
    }
    let mut data = vec![header.join(","), units.join(",")];
    for (flag, p, track, nature, year) in rows {
        let mut r = vec![""; 174];
        r[..18].copy_from_slice(&[
            "2000001N01001",
            year,
            "WP",
            "TEST",
            "2000-01-01 00:00:00",
            nature,
            track,
            flag,
            "jtwc_wp",
            p,
            "0",
            "179",
            "950",
            "0",
            "-179",
            "940",
            "0",
            "180",
        ]);
        data.push(r.join(","));
    }
    data.join("\n")
}
#[test]
fn oriented_pairs_and_boundary() {
    let s = source(&[("OVO____________", "955", "main", "TS", "2000")]);
    let mut v = vec![];
    let mut c = vec![];
    let stats = run(s.as_bytes(), &mut v, &mut c).unwrap();
    assert_eq!(stats.pairs, 3);
    assert_eq!(stats.matched, 1);
    let pairs = String::from_utf8(v).unwrap();
    assert!(pairs.contains("USA,TOKYO,5,222.390,OV,jtwc_wp,1"));
    assert!(pairs.contains("TOKYO,CMA,10,111.195,VO,,0"));
    assert!(
        String::from_utf8(c)
            .unwrap()
            .contains("2000,WP,1,1,1,0,0,1,1,1,1")
    );
}
#[test]
fn exclude_missing_and_interpolated() {
    for (flag, p) in [
        ("PIO____________", "945"),
        ("I_O____________", "970"),
        ("OO_____________", ""),
    ] {
        let s = source(&[(flag, p, "main", "TS", "2000")]);
        let n = run(s.as_bytes(), vec![], vec![]).unwrap();
        assert_eq!((n.eligible, n.pairs), (1, 0));
    }
}
#[test]
fn sample_gates() {
    for (t, x, y) in [
        ("PROVISIONAL", "TS", "2000"),
        ("main", "ET", "2000"),
        ("main", "TS", "2025"),
        ("main", "TS", "1979"),
    ] {
        let s = source(&[("OO_____________", "950", t, x, y)]);
        assert_eq!(run(s.as_bytes(), vec![], vec![]).unwrap().eligible, 0);
    }
}
#[test]
fn duplicates_invalid_flags_and_rogue_values() {
    let good = ("OO_____________", "950", "main", "TS", "2000");
    for s in [
        source(&[good, good]),
        source(&[("XO_____________", "950", "main", "TS", "2000")]),
        source(&[("OO_____________", "0", "main", "TS", "2000")]),
        source(&[good]).replace("degrees_north", "radians"),
    ] {
        assert!(run(s.as_bytes(), vec![], vec![]).is_err());
    }
}
#[test]
fn triple_uses_intersection_before_peak_selection() {
    let fixture = source(&[("OO_O___________", "955", "main", "TS", "2000")]);
    let mut data: Vec<Vec<_>> = fixture
        .lines()
        .map(|line| line.split(',').map(str::to_string).collect())
        .collect();
    data[0][39] = "DIST2LAND".into();
    data[1][39] = "km".into();
    data[2][39] = "150".into();
    for (i, c) in "USA TOKYO CMA HKO KMA NEWDELHI REUNION BOM NADI WELLINGTON"
        .split_whitespace()
        .enumerate()
    {
        data[0][40 + i] = format!("{c}_WIND");
        data[1][40 + i] = "kts".into();
    }
    data[2][40] = "70".into();
    data[2][41] = "60".into();
    data[2][43] = "55".into();
    let mut late = data[2].clone();
    late[4] = "2000-01-01 06:00:00".into();
    late[7] = "OO_I___________".into();
    late[40] = "90".into();
    data.push(late);
    let csv = data
        .iter()
        .map(|r| r.join(","))
        .collect::<Vec<_>>()
        .join("\n");
    let (mut pairs, mut triple) = (vec![], vec![]);
    stormledger::wind::wind_with_triples(csv.as_bytes(), &mut pairs, &mut triple).unwrap();
    let common = String::from_utf8(triple).unwrap();
    assert_eq!(common.lines().count(), 4);
    assert!(common.contains("d100,WP,jtwc_wp,TOKYO,2000001N01001,2000,TEST,1,70,60,"));
    assert!(
        String::from_utf8(pairs)
            .unwrap()
            .contains("d100,WP,jtwc_wp,TOKYO,2000001N01001,2000,TEST,2,90,60,")
    );
}
