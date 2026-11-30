//! The macOS screen picker: NSColorSampler, the magnifier everyone already knows.

#[cfg(target_os = "macos")]
pub fn pick(app: &tauri::AppHandle) -> Option<[u8; 3]> {
    use block2::RcBlock;
    use objc2_app_kit::{NSColor, NSColorSampler};
    use std::sync::mpsc;
    use std::time::Duration;

    let (tx, rx) = mpsc::channel::<Option<[u8; 3]>>();
    let tx = std::sync::Mutex::new(tx);
    let started = app.run_on_main_thread(move || {
        let sampler = NSColorSampler::new();
        let keep = sampler.clone();
        let block = RcBlock::new(move |color: *mut NSColor| {
            let _keep = &keep;
            let out = if color.is_null() {
                None
            } else {
                let c = unsafe { &*color };
                let f = |v: f64| (v.clamp(0.0, 1.0) * 255.0).round() as u8;
                Some([f(c.redComponent()), f(c.greenComponent()), f(c.blueComponent())])
            };
            if let Ok(t) = tx.lock() {
                let _ = t.send(out);
            }
        });
        unsafe { sampler.showSamplerWithSelectionHandler(&block) };
    });
    if started.is_err() {
        return None;
    }
    rx.recv_timeout(Duration::from_secs(120)).ok().flatten()
}

#[cfg(not(target_os = "macos"))]
pub fn pick(_app: &tauri::AppHandle) -> Option<[u8; 3]> {
    // shortcut: no Windows picker yet; hex paste and photo upload still work.
    None
}
