//! Palette export: a plain PNG of the swatches, no fonts, no dependencies beyond `png`.

use std::path::Path;

const W: u32 = 1440;
const H: u32 = 760;
const MARGIN: u32 = 48;
const GAP: u32 = 6;

pub fn save(path: &Path, rgb: &[[u8; 3]]) -> Result<(), String> {
    let n = rgb.len().max(1) as u32;
    let inner = W - MARGIN * 2;
    let band = (inner - GAP * (n - 1)) / n;
    let paper = [239u8, 231, 216];
    let mut buf = vec![0u8; (W * H * 3) as usize];
    for y in 0..H {
        for x in 0..W {
            let i = ((y * W + x) * 3) as usize;
            let px = if x < MARGIN || x >= W - MARGIN || y < MARGIN || y >= H - MARGIN {
                paper
            } else {
                let rel = x - MARGIN;
                let slot = rel / (band + GAP);
                let start = slot * (band + GAP);
                if slot < n && rel - start < band {
                    rgb[slot as usize]
                } else {
                    paper
                }
            };
            buf[i..i + 3].copy_from_slice(&px);
        }
    }
    let file = std::fs::File::create(path).map_err(|e| e.to_string())?;
    let w = std::io::BufWriter::new(file);
    let mut enc = png::Encoder::new(w, W, H);
    enc.set_color(png::ColorType::Rgb);
    enc.set_depth(png::BitDepth::Eight);
    let mut writer = enc.write_header().map_err(|e| e.to_string())?;
    writer.write_image_data(&buf).map_err(|e| e.to_string())?;
    Ok(())
}
