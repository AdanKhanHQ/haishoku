//! Favourites: one small JSON file, addressed by path so the rules are testable.

use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Serialize, Deserialize, Default, Clone, PartialEq, Debug)]
pub struct Fav {
    pub colors: Vec<u16>,
    pub combos: Vec<u16>,
}

impl Fav {
    /// A missing or corrupt file is an empty collection, not an error: losing a star is
    /// never worth refusing to open the app.
    pub fn load(path: &Path) -> Fav {
        std::fs::read_to_string(path)
            .ok()
            .and_then(|s| serde_json::from_str(&s).ok())
            .unwrap_or_default()
    }

    pub fn toggle(mut self, kind: &str, id: u16) -> Fav {
        let list = if kind == "combo" { &mut self.combos } else { &mut self.colors };
        match list.iter().position(|x| *x == id) {
            Some(i) => {
                list.remove(i);
            }
            None => list.push(id),
        }
        self.colors.sort_unstable();
        self.combos.sort_unstable();
        self
    }

    pub fn save(&self, path: &Path) {
        if let Some(dir) = path.parent() {
            let _ = std::fs::create_dir_all(dir);
        }
        let Ok(json) = serde_json::to_string_pretty(self) else { return };
        // Write-then-rename: a crash mid-write must not leave a truncated favourites file,
        // which `load` would read as "no favourites" and the next save would overwrite.
        let tmp = path.with_extension("json.tmp");
        if std::fs::write(&tmp, json).is_ok() && std::fs::rename(&tmp, path).is_err() {
            let _ = std::fs::remove_file(&tmp);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;

    fn temp(name: &str) -> PathBuf {
        std::env::temp_dir().join(format!("haishoku-fav-{}-{name}", std::process::id()))
    }

    #[test]
    fn toggling_twice_returns_to_empty() {
        let starred = Fav::default().toggle("color", 2).toggle("combo", 176);
        assert_eq!(starred.colors, vec![2]);
        assert_eq!(starred.combos, vec![176]);
        let cleared = starred.toggle("color", 2).toggle("combo", 176);
        assert_eq!(cleared, Fav::default());
    }

    #[test]
    fn a_missing_or_corrupt_file_is_simply_empty() {
        let path = temp("corrupt.json");
        assert_eq!(Fav::load(&path), Fav::default());
        std::fs::write(&path, "{ not json").unwrap();
        assert_eq!(Fav::load(&path), Fav::default());
        let _ = std::fs::remove_file(&path);
    }

    #[test]
    fn save_then_load_roundtrips_and_creates_the_folder() {
        let dir = temp("nested");
        let path = dir.join("favourites.json");
        Fav::default().toggle("combo", 12).save(&path);
        assert_eq!(Fav::load(&path).combos, vec![12]);
        assert!(!dir.join("favourites.json.tmp").exists(), "temporary file left behind");
        let _ = std::fs::remove_dir_all(&dir);
    }
}
