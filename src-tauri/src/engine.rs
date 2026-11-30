//! The Haishoku engine: a 23,329-parameter DeepSets scorer over palette members.
//!
//! Measured on 5-fold cross-validation over the book's 348 combinations, it ranks
//! held-out combinations above random sets of book colours 0.598 of the time, against
//! 0.565 for a hand-written heuristic, and loses to that heuristic on 2 of the 5 folds.
//! It is a taste prior, not a truth claim, and the interface shows its order, never its
//! probability: the raw outputs are compressed near zero (median 0.011 across the book's
//! own palettes). See docs/adr/0002-harmony-engine.md.

use crate::dataset;
use std::sync::OnceLock;

const SLOTS: usize = 4;
const H0: usize = 48;
const H1: usize = 48;
const POOL: usize = 96;
const H2: usize = 128;
const H3: usize = 64;

const PARAMS: usize =
    4 * H0 + H0 + H0 * H1 + H1 + POOL * H2 + H2 + H2 * H3 + H3 + H3 + 1;

static BLOB: &[u8] = include_bytes!("../../engine/weights.bin");

/// Owns the byte layout of `weights.bin`. The exporter, this struct and the golden test are
/// the only places that may know the order; nothing re-slices the blob per call.
struct Weights {
    w0: Vec<f32>,
    b0: Vec<f32>,
    w1: Vec<f32>,
    b1: Vec<f32>,
    w2: Vec<f32>,
    b2: Vec<f32>,
    w3: Vec<f32>,
    b3: Vec<f32>,
    w4: Vec<f32>,
    b4: Vec<f32>,
}

impl Weights {
    fn from_bytes(blob: &[u8]) -> Self {
        assert_eq!(blob.len(), PARAMS * 4, "engine/weights.bin is not the trained layout");
        let all: Vec<f32> = blob
            .chunks_exact(4)
            .map(|b| f32::from_le_bytes([b[0], b[1], b[2], b[3]]))
            .collect();
        let mut at = 0usize;
        let mut take = |n: usize| {
            let slice = all[at..at + n].to_vec();
            at += n;
            slice
        };
        Self {
            w0: take(4 * H0),
            b0: take(H0),
            w1: take(H0 * H1),
            b1: take(H1),
            w2: take(POOL * H2),
            b2: take(H2),
            w3: take(H2 * H3),
            b3: take(H3),
            w4: take(H3),
            b4: take(1),
        }
    }

    fn score(&self, ids: &[u16]) -> f32 {
        let n = ids.len().min(SLOTS);
        if n < 2 {
            return 0.0;
        }
        // Four features per slot: L, a, b and a presence mask. The mask is not decoration —
        // the trained encoder reads it, and dropping it shifts every activation.
        let mut e2 = [[0f32; H1]; SLOTS];
        for (s, slot) in e2.iter_mut().enumerate() {
            let mut x = [0f32; 4];
            if s < n {
                if let Some(c) = dataset::color(ids[s]) {
                    x = [c.lab[0] / 100.0, c.lab[1] / 128.0, c.lab[2] / 128.0, 1.0];
                }
            }
            let mut e1 = [0f32; H0];
            for j in 0..H0 {
                let mut acc = self.b0[j];
                for i in 0..4 {
                    acc += x[i] * self.w0[i * H0 + j];
                }
                e1[j] = acc.max(0.0);
            }
            for j in 0..H1 {
                let mut acc = self.b1[j];
                for i in 0..H0 {
                    acc += e1[i] * self.w1[i * H1 + j];
                }
                slot[j] = acc.max(0.0);
            }
        }
        let mut pooled = [0f32; POOL];
        for j in 0..H1 {
            let mut sum = 0.0;
            let mut max = f32::MIN;
            for slot in e2.iter().take(n) {
                sum += slot[j];
                max = max.max(slot[j]);
            }
            pooled[j] = sum / n as f32;
            pooled[H1 + j] = max;
        }
        let mut h = [0f32; H2];
        for (j, unit) in h.iter_mut().enumerate() {
            let mut acc = self.b2[j];
            for i in 0..POOL {
                acc += pooled[i] * self.w2[i * H2 + j];
            }
            *unit = acc.max(0.0);
        }
        let mut h2 = [0f32; H3];
        for (j, unit) in h2.iter_mut().enumerate() {
            let mut acc = self.b3[j];
            for i in 0..H2 {
                acc += h[i] * self.w3[i * H3 + j];
            }
            *unit = acc.max(0.0);
        }
        let mut z = self.b4[0];
        for i in 0..H3 {
            z += h2[i] * self.w4[i];
        }
        1.0 / (1.0 + (-z).exp())
    }
}

fn weights() -> &'static Weights {
    static W: OnceLock<Weights> = OnceLock::new();
    W.get_or_init(|| Weights::from_bytes(BLOB))
}

/// Score a set of Colour indices in 0..1: "does this look like it belongs in the book?"
pub fn score(ids: &[u16]) -> f32 {
    weights().score(ids)
}

#[cfg(test)]
mod tests {
    use super::*;

    /// The interface shows order, not this number: the net's outputs are compressed near
    /// zero (book palettes median 0.011), so a raw probability would read as "1% good".
    #[test]
    fn matches_the_training_scripts_forward_pass() {
        for (n, expected) in [(1u16, 0.079182f32), (176, 0.002161), (348, 0.007073)] {
            let got = score(dataset::combo(n));
            assert!((got - expected).abs() < 1e-4, "combination {n}: {got} vs {expected}");
        }
    }

    #[test]
    fn weights_load_and_scores_are_probabilities() {
        let s = score(dataset::combo(176));
        assert!(s > 0.0 && s < 1.0, "score out of range: {s}");
    }

    #[test]
    fn order_does_not_matter() {
        let mut ids = dataset::combo(1).to_vec();
        let forward = score(&ids);
        ids.reverse();
        assert!((score(&ids) - forward).abs() < 1e-5);
    }

    #[test]
    fn scoring_is_deterministic_and_bounded() {
        for n in [1u16, 42, 176, 348] {
            let ids = dataset::combo(n);
            let a = score(ids);
            assert_eq!(a, score(ids));
            assert!((0.0..=1.0).contains(&a));
        }
    }
}
