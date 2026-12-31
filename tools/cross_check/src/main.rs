//! Reads one case per line (password, then user inputs, separated by tabs) and prints one line with what the
//! Rust crate zxcvbn 3.1.2 says: password, score, guesses, guesses_log10, feedback, then each match.
use std::io::{self, BufRead, Write};
use zxcvbn::matching::{patterns::MatchPattern, Match};

fn describe(m: &Match) -> String {
    let detail = match &m.pattern {
        MatchPattern::Dictionary(d) => {
            let mut sub: Vec<String> = d.sub.iter().flatten().map(|(k, v)| format!("{k}{v}")).collect();
            sub.sort();
            format!(
                "dictionary,{:?},{},{},{},{},{},{},{},{}",
                d.dictionary_name, d.matched_word, d.rank, d.reversed as u8, d.l33t as u8, sub.join(";"),
                d.uppercase_variations, d.l33t_variations, d.base_guesses
            )
        }
        MatchPattern::Spatial(s) => format!("spatial,{},{},{}", s.graph, s.turns, s.shifted_count),
        MatchPattern::Repeat(r) => format!("repeat,{},{},{}", r.base_token, r.base_guesses, r.repeat_count),
        MatchPattern::Sequence(s) => format!("sequence,{},{},{}", s.sequence_name, s.sequence_space, s.ascending as u8),
        MatchPattern::Regex(r) => format!("regex,{},{}", r.regex_name, r.regex_match.join(";")),
        MatchPattern::Date(d) => format!("date,{},{},{},{}", d.separator, d.year, d.month, d.day),
        MatchPattern::BruteForce => "bruteforce".to_string(),
    };
    format!("{}-{},{},{},{}", m.i, m.j, m.token, m.guesses.map_or("none".to_string(), |g| g.to_string()), detail)
}

fn main() {
    let out = io::stdout();
    let mut out = io::BufWriter::new(out.lock());
    for line in io::stdin().lock().split(b'\n') {
        let line = String::from_utf8(line.unwrap()).unwrap();
        let mut parts = line.split('\t');
        let password = parts.next().unwrap();
        let inputs: Vec<&str> = parts.collect();
        let e = zxcvbn::zxcvbn(password, &inputs);
        let feedback = e.feedback().map_or("none".to_string(), |f| {
            let w = f.warning().map_or(String::new(), |w| w.to_string());
            let s: Vec<String> = f.suggestions().iter().map(|s| s.to_string()).collect();
            format!("{w}|{}", s.join("|"))
        });
        let seq: Vec<String> = e.sequence().iter().map(describe).collect();
        writeln!(out, "{}\t{}\t{}\t{:.6}\t{}\t{}", password, u8::from(e.score()), e.guesses(), e.guesses_log10(), feedback, seq.join("\t")).unwrap();
    }
}
