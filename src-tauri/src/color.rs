//! Colour science: sRGB <-> CIELAB, LCh rotation, and CIEDE2000 distance.
//! ΔE2000 rather than RGB distance because the book's colours are perceptual.

pub fn rgb_to_lab(rgb: [u8; 3]) -> [f32; 3] {
    let lin = |v: u8| {
        let v = v as f32 / 255.0;
        if v > 0.04045 {
            ((v + 0.055) / 1.055).powf(2.4)
        } else {
            v / 12.92
        }
    };
    let (r, g, b) = (lin(rgb[0]), lin(rgb[1]), lin(rgb[2]));
    let x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047;
    let y = 0.2126 * r + 0.7152 * g + 0.0722 * b;
    let z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883;
    let f = |t: f32| {
        if t > 0.008856 {
            t.cbrt()
        } else {
            7.787 * t + 16.0 / 116.0
        }
    };
    let (fx, fy, fz) = (f(x), f(y), f(z));
    [
        116.0 * fy - 16.0,
        500.0 * (fx - fy),
        200.0 * (fy - fz),
    ]
}

#[cfg(test)]
pub fn lab_to_rgb(lab: [f32; 3]) -> [u8; 3] {
    let fy = (lab[0] + 16.0) / 116.0;
    let fx = fy + lab[1] / 500.0;
    let fz = fy - lab[2] / 200.0;
    let inv = |t: f32| {
        let t3 = t * t * t;
        if t3 > 0.008856 {
            t3
        } else {
            (t - 16.0 / 116.0) / 7.787
        }
    };
    let x = inv(fx) * 0.95047;
    let y = inv(fy);
    let z = inv(fz) * 1.08883;
    let r = 3.2406 * x - 1.5372 * y - 0.4986 * z;
    let g = -0.9689 * x + 1.8758 * y + 0.0415 * z;
    let b = 0.0557 * x - 0.2040 * y + 1.0570 * z;
    let gamma = |v: f32| {
        let v = v.clamp(0.0, 1.0);
        let s = if v > 0.0031308 {
            1.055 * v.powf(1.0 / 2.4) - 0.055
        } else {
            12.92 * v
        };
        (s * 255.0).round().clamp(0.0, 255.0) as u8
    };
    [gamma(r), gamma(g), gamma(b)]
}

pub fn lab_to_lch(lab: [f32; 3]) -> [f32; 3] {
    let c = (lab[1] * lab[1] + lab[2] * lab[2]).sqrt();
    let mut h = lab[2].atan2(lab[1]).to_degrees();
    if h < 0.0 {
        h += 360.0;
    }
    [lab[0], c, h]
}

pub fn lch_to_lab(lch: [f32; 3]) -> [f32; 3] {
    let r = lch[2].to_radians();
    [lch[0], lch[1] * r.cos(), lch[1] * r.sin()]
}

/// Rotate a colour's hue, keeping lightness and chroma: the raw material of every
/// harmony rule in the app.
pub fn rotate(lab: [f32; 3], degrees: f32) -> [f32; 3] {
    let mut lch = lab_to_lch(lab);
    lch[2] = (lch[2] + degrees).rem_euclid(360.0);
    lch_to_lab(lch)
}

pub fn shift(lab: [f32; 3], dl: f32, chroma: f32) -> [f32; 3] {
    let lch = lab_to_lch(lab);
    lch_to_lab([(lch[0] + dl).clamp(0.0, 100.0), lch[1] * chroma, lch[2]])
}

fn atan2_deg(y: f32, x: f32) -> f32 {
    let mut d = y.atan2(x).to_degrees();
    if d < 0.0 {
        d += 360.0;
    }
    d
}

fn pow7(v: f32) -> f32 {
    v.clamp(0.0, 120.0).powi(7)
}

pub fn delta_e(a: [f32; 3], b: [f32; 3]) -> f32 {
    let (l1, a1, b1) = (a[0], a[1], a[2]);
    let (l2, a2, b2) = (b[0], b[1], b[2]);
    let c1 = (a1 * a1 + b1 * b1).sqrt();
    let c2 = (a2 * a2 + b2 * b2).sqrt();
    let cbar = (c1 + c2) / 2.0;
    let g = 0.5 * (1.0 - (pow7(cbar) / (pow7(cbar) + pow7(25.0))).sqrt());
    let (ap1, ap2) = ((1.0 + g) * a1, (1.0 + g) * a2);
    let cp1 = (ap1 * ap1 + b1 * b1).sqrt();
    let cp2 = (ap2 * ap2 + b2 * b2).sqrt();
    let hp1 = atan2_deg(b1, ap1);
    let hp2 = atan2_deg(b2, ap2);
    let dl = l2 - l1;
    let dc = cp2 - cp1;
    let mut dh = hp2 - hp1;
    if cp1 * cp2 == 0.0 {
        dh = 0.0;
    } else if dh > 180.0 {
        dh -= 360.0;
    } else if dh < -180.0 {
        dh += 360.0;
    }
    let dhh = 2.0 * (cp1 * cp2).sqrt() * (dh.to_radians() / 2.0).sin();
    let lbar = (l1 + l2) / 2.0;
    let cpbar = (cp1 + cp2) / 2.0;
    let hpbar = if cp1 * cp2 == 0.0 {
        hp1 + hp2
    } else if (hp1 - hp2).abs() <= 180.0 {
        (hp1 + hp2) / 2.0
    } else if hp1 + hp2 < 360.0 {
        (hp1 + hp2 + 360.0) / 2.0
    } else {
        (hp1 + hp2 - 360.0) / 2.0
    };
    let t = 1.0 - 0.17 * (hpbar - 30.0).to_radians().cos()
        + 0.24 * (2.0 * hpbar).to_radians().cos()
        + 0.32 * (3.0 * hpbar + 6.0).to_radians().cos()
        - 0.20 * (4.0 * hpbar - 63.0).to_radians().cos();
    let dtheta = 30.0 * (-(((hpbar - 275.0) / 25.0).powi(2))).exp();
    let rc = 2.0 * (pow7(cpbar) / (pow7(cpbar) + pow7(25.0))).sqrt();
    let sl = 1.0 + (0.015 * (lbar - 50.0).powi(2)) / (20.0 + (lbar - 50.0).powi(2)).sqrt();
    let sc = 1.0 + 0.045 * cpbar;
    let sh = 1.0 + 0.015 * cpbar * t;
    let rt = -(2.0 * dtheta).to_radians().sin() * rc;
    let (tl, tc, th) = (dl / sl, dc / sc, dhh / sh);
    (tl * tl + tc * tc + th * th + rt * tc * th).sqrt()
}

pub fn hex_to_rgb(hex: &str) -> Option<[u8; 3]> {
    let h = hex.trim().trim_start_matches('#');
    if h.len() != 6 {
        return None;
    }
    let p = |i: usize| u8::from_str_radix(&h[i..i + 2], 16).ok();
    Some([p(0)?, p(2)?, p(4)?])
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn white_and_black_are_where_they_belong() {
        let w = rgb_to_lab([255, 255, 255]);
        let k = rgb_to_lab([0, 0, 0]);
        assert!((w[0] - 100.0).abs() < 0.2, "white L* was {}", w[0]);
        assert!(k[0].abs() < 0.2, "black L* was {}", k[0]);
    }

    #[test]
    fn rgb_roundtrips_within_one_step() {
        for rgb in [[255, 179, 240], [44, 76, 84], [240, 196, 106], [12, 12, 12]] {
            assert_eq!(lab_to_rgb(rgb_to_lab(rgb)), rgb);
        }
    }

    #[test]
    fn identical_colours_have_no_distance() {
        let lab = rgb_to_lab([255, 166, 217]);
        assert!(delta_e(lab, lab) < 1e-4);
    }

    #[test]
    fn distance_is_symmetric_and_ordered() {
        let a = rgb_to_lab([255, 166, 217]);
        let b = rgb_to_lab([255, 115, 153]);
        let c = rgb_to_lab([20, 40, 90]);
        assert!((delta_e(a, b) - delta_e(b, a)).abs() < 1e-3);
        assert!(delta_e(a, b) < delta_e(a, c), "near and far colours are misordered");
    }

    #[test]
    fn hue_rotation_comes_home_after_a_full_turn() {
        let lab = rgb_to_lab([255, 120, 140]);
        let back = rotate(lab, 360.0);
        assert!(delta_e(lab, back) < 1e-2);
        assert!((delta_e(lab, rotate(lab, 180.0)) - 60.0).abs() < 35.0);
    }
}
