# app preset (desktop app, e.g. macOS)
new-project finds the build (Xcode, Swift Package, Electron/Tauri, CMake) and writes `verify.build`,
`verify.test` and a `rebuild` that builds AND installs/launches the app. UI follows `gsdf-style` unless
the project names another look. Signing/notarisation is a milestone step, not a per-phase verify.
