#![cfg_attr(windows, windows_subsystem = "windows")]

#[cfg(windows)]
mod win;
#[cfg(target_os = "linux")]
use tauri::WebviewWindowBuilder;
#[cfg(target_os = "linux")]
use webkit2gtk::{WebResourceExt, WebViewExt, URIRequestExt, URIResponseExt};

fn main() {
    tauri::Builder::default()
        .setup(setup)
        .run(tauri::generate_context!())
        .expect("Unable to start Purrvana");
}

#[cfg(windows)]
use win::setup;

#[cfg(target_os = "linux")]
fn setup(app: &mut tauri::App) -> Result<(), Box<dyn std::error::Error>> {
    let exe = std::env::current_exe()?;
    let extensions = exe.parent().unwrap().join("../lib/purrvana");
    let window = WebviewWindowBuilder::from_config(app, &app.config().app.windows[0])?
        .extensions_path(extensions)
        .on_new_window(|url, _| {
            if url.as_str() == "https://github.com/tannerspaw" {
                std::thread::spawn(move || {
                    let _ = std::process::Command::new("xdg-open").arg(url.as_str()).status();
                });
            }
            tauri::webview::NewWindowResponse::Deny
        })
        .build()?;
    let handle = window.clone();
    // Cross-origin frames do not expose HTTP status to the page.
    window.with_webview(move |view| {
        view.inner().connect_resource_load_started(move |_, resource, request| {
            let Some(uri) = request.uri() else { return };
            let Some(id) = uri.strip_prefix("https://www.youtube.com/embed/")
                .and_then(|path| path.split('?').next()) else { return };
            if id.len() != 11 || !id.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-' || b == b'_') {
                return;
            }
            let video = id.to_owned();
            let target = handle.clone();
            resource.connect_finished(move |res| {
                let Some(response) = res.response() else { return };
                let status = response.status_code();
                if (400..600).contains(&status) {
                    let _ = target.eval(&format!(
                        "window.dispatchEvent(new CustomEvent('youtube-http-error',{{detail:{{video:'{video}',status:{status}}}}}))"
                    ));
                }
            });
        });
    })?;
    Ok(())
}
