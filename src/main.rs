use std::{
    env,
    fs::{self, File},
    io::{BufReader, BufWriter},
    path::PathBuf,
};
fn main() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() == 3
        && (args[0] == "atlas"
            || args[0] == "channels"
            || args[0] == "regimes"
            || args[0] == "breaks")
    {
        let src = BufReader::new(File::open(&args[1])?);
        let file = BufWriter::new(File::create_new(&args[2])?);
        let result = if args[0] == "atlas" {
            stormledger::atlas::run(src, file)
        } else if args[0] == "breaks" {
            stormledger::breaks::run(src, file)
        } else if args[0] == "regimes" {
            stormledger::regimes::run(src, file)
        } else {
            stormledger::channels::run(src, file)
        };
        if let Err(e) = result {
            let _ = fs::remove_file(&args[2]);
            return Err(e.into());
        }
        return Ok(());
    }
    if args.len() == 4 && args[0] == "reliability" {
        let a = BufReader::new(File::open(&args[1])?);
        let b = BufReader::new(File::open(&args[2])?);
        let f = BufWriter::new(File::create_new(&args[3])?);
        if let Err(e) = stormledger::reliability::run(a, b, f) {
            let _ = fs::remove_file(&args[3]);
            return Err(e.into());
        }
        return Ok(());
    }
    if args.len() == 4 && args[0] == "identity" {
        let a = BufReader::new(File::open(&args[1])?);
        let b = BufReader::new(File::open(&args[2])?);
        let dir = PathBuf::from(&args[3]);
        fs::create_dir(&dir)?;
        let create = |file: &str| File::create_new(dir.join(file)).map(BufWriter::new);
        stormledger::identity::run(
            a,
            b,
            create("identity_tracks.csv")?,
            create("identity_geometry.csv")?,
        )?;
        return Ok(());
    }
    if args.len() == 4 && args[0] == "normalize" {
        let new = match args[1].to_str() {
            Some("v04r00") => false,
            Some("v04r01") => true,
            _ => return Err("Unknown edition".into()),
        };
        let input = BufReader::new(File::open(&args[2])?);
        let output = BufWriter::new(File::create_new(&args[3])?);
        if let Err(e) = stormledger::revisions::normalize(input, output, new) {
            let _ = fs::remove_file(&args[3]);
            return Err(e.into());
        }
        return Ok(());
    }
    if args.len() != 2 {
        return Err("Usage: stormledger INPUT.csv NEW_OUTPUT_DIRECTORY".into());
    }
    let output = PathBuf::from(&args[1]);
    let open = || File::open(&args[0]).map(BufReader::new);
    let create = |file: &str| File::create(output.join(file)).map(BufWriter::new);
    let input = open()?;
    fs::create_dir(&output)?;
    let result = (|| -> std::io::Result<()> {
        let counts = stormledger::run(input, create("pairs.csv")?, create("coverage.csv")?)?;
        let wind = stormledger::wind::wind_with_triples(
            open()?,
            create("wind_inputs.csv")?,
            create("triple_inputs.csv")?,
        )?;
        println!("{counts:?}\n{wind:?}");
        Ok(())
    })();
    if let Err(e) = result {
        for name in [
            "pairs.csv",
            "coverage.csv",
            "wind_inputs.csv",
            "triple_inputs.csv",
        ] {
            let _ = fs::remove_file(output.join(name));
        }
        let _ = fs::remove_dir(output);
        return Err(e.into());
    }
    Ok(())
}
