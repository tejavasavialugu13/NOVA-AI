use tauri::webview::{PermissionKind, PermissionResponse};

#[cfg(desktop)]
#[tauri::command]
fn print_webview(window: tauri::WebviewWindow) -> Result<(), String> {
    window
        .print()
        .map_err(|error| format!("Could not open the macOS print dialog: {error}"))
}

#[cfg(mobile)]
#[tauri::command]
fn print_webview() -> Result<(), String> {
    Err("Native printing is not available on mobile.".to_string())
}


#[cfg_attr(mobile, tauri::mobile_entry_point)]
pub fn run() {
    tauri::Builder::default()
        .plugin(tauri_plugin_dialog::init())
        .plugin(tauri_plugin_fs::init())
        .on_permission_request(|_webview, kind| {
            match kind {
                PermissionKind::Camera | PermissionKind::Microphone => {
                    println!("NOVA media permission requested: {:?}", kind);
                    PermissionResponse::Default
                }
                _ => PermissionResponse::Default,
            }
        })
        .setup(|app| {
            if cfg!(debug_assertions) {
                app.handle().plugin(
                    tauri_plugin_log::Builder::default()
                        .level(log::LevelFilter::Info)
                        .build(),
                )?;
            }

            Ok(())
        })
        .invoke_handler(tauri::generate_handler![print_webview])
        .run(tauri::generate_context!())
        .expect("error while building tauri application");
}
