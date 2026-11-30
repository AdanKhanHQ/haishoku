# Desktop shell: Tauri 2 with a plain HTML/TypeScript front end

Haishoku is an offline, one-window dictionary over 159 colours and 348 combinations, and
must stay a small downloadable app for macOS now and Windows later. Tauri 2 renders in the
system WebView for an ~8 MB bundle, and this machine already has Rust 1.98 and Node 26, so
there is no toolchain to install; the Windows target comes free from the same codebase.

Considered and rejected: native SwiftUI (no Xcode on this machine, macOS-only, and a
hand-assembled `.app` bundle to iterate), Electron (~200 MB to show a colour grid), and a
plain local web page (not a desktop app — no window, no dock presence).
