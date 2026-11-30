//! One query language: a name, a hex/RGB/CMYK value, or the book's index number.

use crate::color::{delta_e, hex_to_rgb, rgb_to_lab};
use crate::dataset::{self, data, Color};
use serde::Serialize;

pub enum Parsed {
    Index(u16),
    Hex([u8; 3]),
    Rgb([u8; 3]),
    Cmyk([f32; 4]),
    Name(String),
}

/// One search result: the Colour's Index, plus the perceptual distance when the query was
/// a value rather than a name, so the interface can admit it snapped to the nearest ink.
#[derive(Serialize)]
pub struct Match {
    pub index: u16,
    pub matched_from: Option<f32>,
}

pub fn parse(q: &str) -> Parsed {
    let t = q.trim();
    if let Some(rgb) = hex_to_rgb(t) {
        return Parsed::Hex(rgb);
    }
    let lower = t.to_lowercase();
    if lower.starts_with("rgb") {
        let nums = nums(t);
        if nums.len() >= 3 {
            return Parsed::Rgb([
                nums[0].min(255.0) as u8,
                nums[1].min(255.0) as u8,
                nums[2].min(255.0) as u8,
            ]);
        }
    }
    // "cmyk 0 35 15 0" is what the interface advertises; "c:0 m:35" is the older spelling.
    if lower.starts_with("cmyk") || (lower.contains('c') && (lower.contains(':') || lower.contains('/'))) {
        let n = nums(t);
        if n.len() >= 3 {
            return Parsed::Cmyk([n[0], n[1], n[2], *n.get(3).unwrap_or(&0.0)]);
        }
    }
    if let Ok(n) = t.parse::<u16>() {
        if (1..=data().colors.len() as u16).contains(&n) {
            return Parsed::Index(n);
        }
    }
    if t.contains(',') {
        let n = nums(t);
        if n.len() >= 3 {
            return Parsed::Rgb([
                n[0].min(255.0) as u8,
                n[1].min(255.0) as u8,
                n[2].min(255.0) as u8,
            ]);
        }
    }
    Parsed::Name(lower)
}

fn nums(s: &str) -> Vec<f32> {
    s.split(|c: char| !(c.is_ascii_digit() || c == '.'))
        .filter(|p| !p.is_empty())
        .filter_map(|p| p.parse::<f32>().ok())
        .collect()
}

fn cmyk_to_rgb(c: [f32; 4]) -> [u8; 3] {
    let (c, m, y, k) = (
        (c[0] / 100.0).clamp(0.0, 1.0),
        (c[1] / 100.0).clamp(0.0, 1.0),
        (c[2] / 100.0).clamp(0.0, 1.0),
        (c[3] / 100.0).clamp(0.0, 1.0),
    );
    let f = |v: f32| ((1.0 - v) * (1.0 - k) * 255.0).round() as u8;
    [f(c), f(m), f(y)]
}

pub fn run(q: &str) -> Vec<Match> {
    match parse(q) {
        Parsed::Index(n) => vec![Match { index: n, matched_from: None }],
        Parsed::Hex(rgb) | Parsed::Rgb(rgb) => nearest_match(rgb_to_lab(rgb)),
        Parsed::Cmyk(c) => nearest_match(rgb_to_lab(cmyk_to_rgb(c))),
        Parsed::Name(q) => by_name(&q),
    }
}

fn nearest_match(lab: [f32; 3]) -> Vec<Match> {
    match dataset::nearest(lab, &[], 0.0) {
        Some(index) => {
            let matched_from = dataset::color(index).map(|c| delta_e(lab, c.lab));
            vec![Match { index, matched_from }]
        }
        None => Vec::new(),
    }
}

fn by_name(q: &str) -> Vec<Match> {
    let tokens: Vec<&str> = q.split_whitespace().collect();
    let mut hits: Vec<(u16, i32)> = Vec::new();
    for c in &data().colors {
        if let Some(score) = name_score(c, &tokens) {
            hits.push((c.index, score));
        }
    }
    hits.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    hits.truncate(40);
    hits.into_iter()
        .map(|(index, _)| Match { index, matched_from: None })
        .collect()
}

fn name_score(c: &Color, tokens: &[&str]) -> Option<i32> {
    if tokens.is_empty() {
        return None;
    }
    let name = c.name.to_lowercase();
    let words: Vec<&str> = name
        .split(|ch: char| !ch.is_alphanumeric())
        .filter(|w| !w.is_empty())
        .collect();
    let mut total = 0;
    for tok in tokens {
        let best = if name == *tok {
            1000
        } else if words.iter().any(|w| w == tok) {
            // A whole word beats a longer word that merely starts with the query, so
            // "pink" finds Hermosa Pink before Pinkish Cinnamon.
            950
        } else if name.starts_with(tok) {
            900
        } else if words.iter().any(|w| w.starts_with(tok)) {
            850
        } else if let Some(p) = name.find(tok) {
            800 - p as i32
        } else {
            let d = words
                .iter()
                .map(|w| levenshtein(w, tok))
                .min()
                .unwrap_or(usize::MAX);
            if d <= 2 {
                700 - (d as i32) * 50
            } else {
                return None;
            }
        };
        total += best;
    }
    Some(total / tokens.len() as i32)
}

fn levenshtein(a: &str, b: &str) -> usize {
    let (a, b): (Vec<char>, Vec<char>) = (a.chars().collect(), b.chars().collect());
    let mut prev: Vec<usize> = (0..=b.len()).collect();
    for i in 1..=a.len() {
        let mut cur = vec![i; b.len() + 1];
        for j in 1..=b.len() {
            let cost = if a[i - 1] == b[j - 1] { 0 } else { 1 };
            cur[j] = (prev[j] + 1).min(cur[j - 1] + 1).min(prev[j - 1] + cost);
        }
        prev = cur;
    }
    prev[b.len()]
}

#[cfg(test)]
mod tests {
    use super::*;

    fn name(m: &Match) -> &'static str {
        &dataset::color(m.index).unwrap().name
    }

    #[test]
    fn typo_still_finds_the_colour() {
        assert_eq!(name(&run("corinthn pink")[0]), "Corinthian Pink");
    }

    #[test]
    fn partial_and_index_and_hex_all_land() {
        assert_eq!(name(&run("corinth")[0]), "Corinthian Pink");
        assert_eq!(name(&run("2")[0]), "Corinthian Pink");
        assert_eq!(name(&run("#ffa6d9")[0]), "Corinthian Pink");
        assert_eq!(name(&run("255,166,217")[0]), "Corinthian Pink");
    }

    #[test]
    fn nonsense_matches_nothing() {
        assert!(run("zzzz qqqq").is_empty());
    }

    #[test]
    fn a_whole_word_outranks_a_longer_word() {
        let first = name(&run("pink")[0]);
        assert!(
            first
                .split(|c: char| !c.is_alphanumeric())
                .any(|w| w.eq_ignore_ascii_case("pink")),
            "first hit for 'pink' was {first}"
        );
    }

    #[test]
    fn cmyk_is_accepted_in_the_spelling_the_interface_shows() {
        assert_eq!(name(&run("cmyk 0 35 15 0")[0]), "Corinthian Pink");
        assert_eq!(name(&run("c:0 m:35 y:15 k:0")[0]), "Corinthian Pink");
        assert_eq!(name(&run("coral")[0]), "Coral Red");
    }

    #[test]
    fn value_queries_report_how_far_they_snapped() {
        let hits = run("#ffa6d8");
        assert_eq!(hits[0].index, 2);
        let de = hits[0].matched_from.expect("value hits must carry their distance");
        assert!(de > 0.0 && de < 2.0, "ΔE was {de}");
        assert!(run("corinth").iter().all(|m| m.matched_from.is_none()));
    }
}
