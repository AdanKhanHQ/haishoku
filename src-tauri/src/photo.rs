//! Photo → palette. No vision model: k-means on downsampled pixels, then each extracted
//! colour is matched to the nearest of the book's inks by CIEDE2000 — exact, instant.

use crate::dataset::nearest_rgb;
use serde::Serialize;

#[derive(Serialize)]
pub struct PhotoOut {
    pub extracted: Vec<String>,
    pub matches: Vec<u16>,
}

pub fn run() -> Result<Option<PhotoOut>, String> {
    let path = rfd::FileDialog::new()
        .add_filter("images", &["png", "jpg", "jpeg", "webp"])
        .pick_file();
    let Some(path) = path else { return Ok(None) };
    // Read the header before decoding: a 30k×30k PNG expands to gigabytes and `resize`
    // only runs after the full bitmap exists.
    let (w, h) = image::ImageReader::open(&path)
        .map_err(|e| format!("could not open image: {e}"))?
        .with_guessed_format()
        .map_err(|e| format!("could not read image: {e}"))?
        .into_dimensions()
        .map_err(|e| format!("could not read image: {e}"))?;
    if too_large(w, h) {
        return Err(format!("image is {w}×{h}; keep it under 40 megapixels"));
    }
    let img = image::open(&path).map_err(|e| format!("could not read image: {e}"))?;
    let small = img.resize(120, 120, image::imageops::FilterType::Triangle).to_rgb8();
    let pixels: Vec<[f32; 3]> = small
        .pixels()
        .map(|p| [p[0] as f32, p[1] as f32, p[2] as f32])
        .collect();
    let centres = kmeans(&pixels, 4, 12);
    let pairs: Vec<([u8; 3], u16)> = centres
        .into_iter()
        .map(|c| [c[0] as u8, c[1] as u8, c[2] as u8])
        .filter_map(|rgb| nearest_rgb(rgb).map(|id| (rgb, id)))
        .collect();
    Ok(Some(PhotoOut {
        extracted: pairs
            .iter()
            .map(|(c, _)| format!("#{:02x}{:02x}{:02x}", c[0], c[1], c[2]))
            .collect(),
        matches: pairs.iter().map(|(_, id)| *id).collect(),
    }))
}

const MAX_PIXELS: u64 = 40_000_000;

fn too_large(w: u32, h: u32) -> bool {
    u64::from(w) * u64::from(h) > MAX_PIXELS
}

fn kmeans(points: &[[f32; 3]], k: usize, iters: usize) -> Vec<[f32; 3]> {
    if points.is_empty() {
        return vec![[0.0; 3]; k];
    }
    let step = points.len() / k;
    let mut centres: Vec<[f32; 3]> = (0..k).map(|i| points[(i * step).min(points.len() - 1)]).collect();
    let mut counts = vec![0usize; k];
    for _ in 0..iters {
        let mut sums = vec![[0.0f32; 3]; k];
        counts = vec![0; k];
        for p in points {
            let mut best = 0;
            let mut bestd = f32::MAX;
            for (i, c) in centres.iter().enumerate() {
                let d = (p[0] - c[0]).powi(2) + (p[1] - c[1]).powi(2) + (p[2] - c[2]).powi(2);
                if d < bestd {
                    bestd = d;
                    best = i;
                }
            }
            counts[best] += 1;
            for j in 0..3 {
                sums[best][j] += p[j];
            }
        }
        for i in 0..k {
            if counts[i] > 0 {
                for j in 0..3 {
                    centres[i][j] = sums[i][j] / counts[i] as f32;
                }
            }
        }
    }
    // Biggest clusters first: the dominant colour of the photo leads the palette.
    let mut pairs: Vec<([f32; 3], usize)> = centres.into_iter().zip(counts).collect();
    pairs.sort_by(|a, b| b.1.cmp(&a.1));
    pairs.into_iter().map(|(c, _)| c).collect()
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn oversized_images_are_refused_before_decoding() {
        assert!(too_large(20_000, 20_000));
        assert!(!too_large(4_000, 3_000));
        assert!(!too_large(u32::MAX, 0));
    }

    #[test]
    fn two_obvious_clusters_separate() {
        let mut pts = vec![[10.0, 10.0, 10.0]; 50];
        pts.extend(vec![[250.0, 250.0, 250.0]; 50]);
        let c = kmeans(&pts, 2, 12);
        let dark = c.iter().filter(|c| c[0] < 50.0).count();
        assert_eq!(dark, 1, "clusters were {c:?}");
    }
}
