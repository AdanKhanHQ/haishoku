//! Harmony rules: rotation in LCh, snapped to the book's own 159 inks so a harmony always
//! looks printed rather than synthetic. Ranked, then locally optimised.

use crate::color::{delta_e, rotate, shift};
use crate::dataset;
use crate::engine;
use serde::Serialize;

#[derive(Serialize, Debug, Clone)]
pub struct Harmony {
    pub family: &'static str,
    pub family_jp: &'static str,
    pub ids: Vec<u16>,
    pub score: f32,
    pub optimised: bool,
}

struct Rule {
    family: &'static str,
    jp: &'static str,
    offsets: &'static [f32],
}

const RULES: &[Rule] = &[
    Rule { family: "complementary", jp: "補色", offsets: &[0.0, 180.0] },
    Rule { family: "analogous", jp: "類似色", offsets: &[-30.0, 0.0, 30.0] },
    Rule { family: "split-complementary", jp: "分裂補色", offsets: &[0.0, 150.0, 210.0] },
    Rule { family: "triadic", jp: "三角配色", offsets: &[0.0, 120.0, 240.0] },
    Rule { family: "tetradic", jp: "四角配色", offsets: &[0.0, 90.0, 180.0, 270.0] },
    Rule { family: "monochromatic", jp: "単色配色", offsets: &[-1.0, 0.0, 1.0] },
];

const MIN_DE: f32 = 7.0;

fn snap(target: [f32; 3], base: u16, used: &[u16]) -> Option<u16> {
    let mut except = used.to_vec();
    except.push(base);
    dataset::nearest(target, &except, MIN_DE)
}

fn candidate(rule: &Rule, base: u16) -> Option<Vec<u16>> {
    let lab = dataset::color(base)?.lab;
    let mut ids: Vec<u16> = Vec::new();
    for off in rule.offsets {
        let target = if rule.family == "monochromatic" {
            shift(lab, off * 20.0, if *off < 0.0 { 0.9 } else { 1.0 })
        } else {
            rotate(lab, *off)
        };
        let pick = if off.abs() < 0.001 {
            base
        } else {
            snap(target, base, &ids)?
        };
        if ids.contains(&pick) {
            return None;
        }
        ids.push(pick);
    }
    (ids.len() >= 2).then_some(ids)
}

/// All harmonies for one colour, best first.
pub fn build(base: u16) -> Vec<Harmony> {
    let mut out: Vec<Harmony> = Vec::new();
    for rule in RULES {
        if let Some(ids) = candidate(rule, base) {
            out.push(Harmony {
                family: rule.family,
                family_jp: rule.jp,
                score: engine::score(&ids),
                ids,
                optimised: false,
            });
        }
    }
    out.sort_by(|a, b| b.score.total_cmp(&a.score));
    out.truncate(6);
    if let Some(best) = out.first().cloned() {
        if let Some((ids, score)) = optimise(&best, base) {
            out.push(Harmony { ids, score, optimised: true, ..best });
            // The optimised set is ranked by its own score, not parked at the end.
            out.sort_by(|a, b| b.score.total_cmp(&a.score));
        }
    }
    out
}

/// Hill-climb one step at a time: swap a member for a nearby ink if the engine likes it.
/// shortcut: greedy local search, no global optimum; upgrade if harmonies start to look
/// repetitive across colours.
fn optimise(start: &Harmony, base: u16) -> Option<(Vec<u16>, f32)> {
    let mut ids = start.ids.clone();
    let mut best = start.score;
    let mut improved = false;
    for _ in 0..3 {
        let mut round_best: Option<(Vec<u16>, f32)> = None;
        for slot in 0..ids.len() {
            // The colour the harmony is for is not a free variable: without this the climb
            // happily trades it away and returns a palette about some other colour.
            if ids[slot] == base {
                continue;
            }
            let current = dataset::color(ids[slot]).map(|c| c.lab);
            let Some(current) = current else { continue };
            for n in nearby(current, &ids, 8) {
                let mut trial = ids.clone();
                trial[slot] = n;
                let s = engine::score(&trial);
                if s > best + 0.001 && round_best.as_ref().map_or(true, |b| s > b.1) {
                    round_best = Some((trial, s));
                }
            }
        }
        match round_best {
            Some((trial, s)) => {
                ids = trial;
                best = s;
                improved = true;
            }
            None => break,
        }
    }
    improved.then_some((ids, best))
}

fn nearby(lab: [f32; 3], used: &[u16], k: usize) -> Vec<u16> {
    let mut all: Vec<(u16, f32)> = dataset::data()
        .colors
        .iter()
        .filter(|c| !used.contains(&c.index))
        .map(|c| (c.index, delta_e(lab, c.lab)))
        .filter(|(_, d)| *d >= MIN_DE)
        .collect();
    all.sort_by(|a, b| a.1.total_cmp(&b.1));
    all.into_iter().take(k).map(|(id, _)| id).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn every_family_produces_distinct_inks() {
        for base in [1u16, 2, 43, 159] {
            let list = build(base);
            assert!(!list.is_empty(), "no harmonies for colour {base}");
            for h in &list {
                assert!((2..=4).contains(&h.ids.len()));
                let mut s = h.ids.clone();
                s.sort_unstable();
                s.dedup();
                assert_eq!(s.len(), h.ids.len(), "duplicate ink in {h:?}");
                assert!(h.score > 0.0 && h.score < 1.0);
            }
            assert!(list.iter().any(|h| !h.optimised));
        }
    }

    #[test]
    fn every_harmony_keeps_the_colour_it_was_built_for() {
        for base in [1u16, 2, 3, 43, 159] {
            let list = build(base);
            assert!(!list.is_empty());
            for h in &list {
                assert!(h.ids.contains(&base), "{:?} dropped its own colour", h);
            }
        }
    }

    #[test]
    fn members_are_book_inks_and_scores_are_ordered() {
        for base in [4u16, 78, 121] {
            let list = build(base);
            for h in &list {
                assert!(h.ids.iter().all(|id| dataset::color(*id).is_some()));
            }
            let plain: Vec<f32> = list.iter().filter(|h| !h.optimised).map(|h| h.score).collect();
            assert!(plain.windows(2).all(|w| w[0] >= w[1]), "harmonies are unsorted");
            if let Some(opt) = list.iter().find(|h| h.optimised) {
                let best_plain = plain.iter().cloned().fold(0.0, f32::max);
                assert!(opt.score >= best_plain, "optimised card is worse than the best rated harmony");
            }
        }
    }
}
