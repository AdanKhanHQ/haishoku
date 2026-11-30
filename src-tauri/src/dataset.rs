use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::sync::OnceLock;

#[derive(Deserialize)]
struct Raw {
    colors: Vec<RawColor>,
}

#[derive(Deserialize)]
struct RawColor {
    index: u16,
    name: String,
    slug: String,
    cmyk_array: [f32; 4],
    rgb_array: [u8; 3],
    combinations: Vec<u16>,
    use_count: u16,
}

/// A Colour is a dictionary entry and carries its own Index. That book number is the only
/// identity used outside this module, so no caller converts between positions and indices.
#[derive(Serialize)]
pub struct Color {
    pub index: u16,
    pub name: String,
    pub slug: String,
    pub hex: String,
    pub rgb: [u8; 3],
    pub cmyk: [f32; 4],
    pub combinations: Vec<u16>,
    pub use_count: u16,
    #[serde(skip)]
    pub lab: [f32; 3],
}

pub struct Data {
    pub colors: Vec<Color>,
    pub combos: BTreeMap<u16, Vec<u16>>,
}

static DATA: OnceLock<Data> = OnceLock::new();

/// The 159 colours and 348 combinations are compiled into the binary: the app is a
/// dictionary, and a dictionary that cannot find its pages is not an app.
pub fn data() -> &'static Data {
    DATA.get_or_init(|| {
        let raw: Raw =
            serde_json::from_str(include_str!("../../colors.json")).expect("embedded colors.json");
        let colors: Vec<Color> = raw
            .colors
            .into_iter()
            .map(|c| Color {
                index: c.index,
                hex: format!("#{:02x}{:02x}{:02x}", c.rgb_array[0], c.rgb_array[1], c.rgb_array[2]),
                lab: crate::color::rgb_to_lab(c.rgb_array),
                name: c.name,
                slug: c.slug,
                cmyk: c.cmyk_array,
                rgb: c.rgb_array,
                combinations: c.combinations,
                use_count: c.use_count,
            })
            .collect();
        let mut combos: BTreeMap<u16, Vec<u16>> = BTreeMap::new();
        for c in &colors {
            for n in &c.combinations {
                combos.entry(*n).or_default().push(c.index);
            }
        }
        Data { colors, combos }
    })
}

/// The one place where a book Index becomes a slot in the vector.
pub fn color(index: u16) -> Option<&'static Color> {
    data().colors.get(index.checked_sub(1)? as usize)
}

pub fn combo(n: u16) -> &'static [u16] {
    data().combos.get(&n).map(Vec::as_slice).unwrap_or(&[])
}

/// Which printed ink is nearest to a value. This lives with the dictionary, not with the
/// colour maths: the maths module knows nothing about the book's 159 colours.
pub fn nearest(lab: [f32; 3], except: &[u16], min_de: f32) -> Option<u16> {
    data()
        .colors
        .iter()
        .filter(|c| !except.contains(&c.index))
        .map(|c| (c.index, crate::color::delta_e(lab, c.lab)))
        .filter(|(_, d)| *d >= min_de)
        .min_by(|a, b| a.1.total_cmp(&b.1))
        .map(|(id, _)| id)
}

pub fn nearest_rgb(rgb: [u8; 3]) -> Option<u16> {
    nearest(crate::color::rgb_to_lab(rgb), &[], 0.0)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_colour_knows_its_own_index() {
        for id in [1u16, 2, 159] {
            assert_eq!(color(id).unwrap().index, id);
        }
        assert!(color(0).is_none());
        assert!(color(160).is_none());
    }

    #[test]
    fn combinations_are_ascending_book_indices() {
        assert_eq!(data().combos.len(), 348);
        for (n, ids) in &data().combos {
            assert!((2..=4).contains(&ids.len()), "combination {n} has {} inks", ids.len());
            assert!(ids.windows(2).all(|w| w[0] < w[1]), "combination {n} is unsorted");
            assert!(ids.iter().all(|id| color(*id).is_some()));
        }
    }

    #[test]
    fn nearest_finds_the_ink_it_was_asked_about() {
        let c = color(2).unwrap();
        assert_eq!(nearest(c.lab, &[], 0.0), Some(2));
        assert_ne!(nearest(c.lab, &[2], 0.0), Some(2));
        assert_eq!(nearest_rgb(c.rgb), Some(2));
    }
}
