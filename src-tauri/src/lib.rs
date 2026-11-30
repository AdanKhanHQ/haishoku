mod color;
mod dataset;
mod engine;
mod export;
mod favourites;
mod harmonies;
mod photo;
mod picker;
mod search;

use serde::Serialize;
use std::path::PathBuf;
use tauri::Manager;

/// A Combination is the book's numbered set of 2–4 inks. It serialises as itself, so the
/// interface sees the domain concept rather than a shape invented for it.
#[derive(Serialize)]
struct Combination {
    n: u16,
    ids: Vec<u16>,
}

fn combination(n: u16) -> Combination {
    Combination { n, ids: dataset::combo(n).to_vec() }
}

#[derive(Serialize)]
struct Boot {
    colors: &'static [dataset::Color],
    favourites: favourites::Fav,
    favourite_combos: Vec<Combination>,
    combinations: usize,
}

#[derive(Serialize)]
struct Detail {
    color: &'static dataset::Color,
    combinations: Vec<Combination>,
    harmonies: Vec<harmonies::Harmony>,
}

fn fav_path(app: &tauri::AppHandle) -> Option<PathBuf> {
    app.path().app_data_dir().ok().map(|d| d.join("favourites.json"))
}

fn load_faves(app: &tauri::AppHandle) -> favourites::Fav {
    fav_path(app).map(|p| favourites::Fav::load(&p)).unwrap_or_default()
}

#[tauri::command]
fn boot(app: tauri::AppHandle) -> Boot {
    let d = dataset::data();
    let favourites = load_faves(&app);
    Boot {
        colors: &d.colors,
        favourite_combos: favourites.combos.iter().map(|n| combination(*n)).collect(),
        combinations: d.combos.len(),
        favourites,
    }
}

#[tauri::command]
fn search(q: String) -> Vec<search::Match> {
    search::run(&q)
}

#[tauri::command]
fn favourite_combos(app: tauri::AppHandle) -> Vec<Combination> {
    load_faves(&app).combos.iter().map(|n| combination(*n)).collect()
}

#[tauri::command]
fn detail(index: u16) -> Option<Detail> {
    let c = dataset::color(index)?;
    Some(Detail {
        color: c,
        combinations: c.combinations.iter().map(|n| combination(*n)).collect(),
        harmonies: harmonies::build(index),
    })
}

#[tauri::command]
fn toggle_favourite(app: tauri::AppHandle, kind: String, id: u16) -> favourites::Fav {
    let path = fav_path(&app);
    let fav = path
        .as_deref()
        .map(favourites::Fav::load)
        .unwrap_or_default()
        .toggle(&kind, id);
    if let Some(p) = path.as_deref() {
        fav.save(p);
    }
    fav
}

#[tauri::command]
// async so the modal save dialog runs off the main-thread IPC handler.
async fn export_png(ids: Vec<u16>, label: String) -> Result<Option<String>, String> {
    // A card carries 2–4 inks. Anything larger overflows the band arithmetic in export::save.
    if ids.is_empty() || ids.len() > 8 {
        return Err("a palette is 1–8 colours".into());
    }
    let rgb: Vec<[u8; 3]> = ids
        .iter()
        .filter_map(|id| dataset::color(*id))
        .map(|c| c.rgb)
        .collect();
    if rgb.is_empty() {
        return Err("nothing to export".into());
    }
    let name = format!("{}.png", label.replace(['/', ':'], "-"));
    let Some(path) = rfd::FileDialog::new().set_file_name(&name).save_file() else {
        return Ok(None);
    };
    export::save(&path, &rgb)?;
    Ok(Some(path.display().to_string()))
}

#[tauri::command]
async fn sample_screen(app: tauri::AppHandle) -> Result<Option<u16>, String> {
    let Some(rgb) = picker::pick(&app) else { return Ok(None) };
    Ok(dataset::nearest_rgb(rgb))
}

#[tauri::command]
async fn read_photo() -> Result<Option<photo::PhotoOut>, String> {
    photo::run()
}

#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .setup(|app| {
            if let Some(w) = app.get_webview_window("main") {
                let _ = w.set_title("配色 Haishoku");
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![
            boot,
            search,
            favourite_combos,
            detail,
            toggle_favourite,
            export_png,
            sample_screen,
            read_photo
        ])
        .run(tauri::generate_context!())
        .expect("error while running Haishoku");
}
