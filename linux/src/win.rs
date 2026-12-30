use tauri::{webview::NewWindowResponse, Manager, WebviewUrl, WebviewWindowBuilder, WindowEvent};
use webview2_com::{take_pwstr, WebResourceRequestedEventHandler, Microsoft::Web::WebView2::Win32::*};
use windows::{
    core::{Interface, HSTRING, PWSTR},
    Win32::UI::Shell::SHCreateMemStream,
};

const HOME: &str = "https://purrvana.example/Purrvana.html";

pub fn setup(app: &mut tauri::App) -> Result<(), Box<dyn std::error::Error>> {
    // IndexedDB is keyed by both the WebView2 profile and the page origin.
    let profile = app.path().local_data_dir()?.join("Purrvana").join("WebView2");
    let mut config = app.config().app.windows[0].clone();
    config.url = WebviewUrl::External("about:blank".parse()?);
    let window = WebviewWindowBuilder::from_config(app, &config)?
        .data_directory(profile)
        .on_navigation(|url| matches!(url.as_str(), HOME | "about:blank"))
        .on_new_window(|url, _| {
            if url.as_str() == "https://github.com/tannerspaw" {
                use windows::Win32::UI::{Shell::ShellExecuteW, WindowsAndMessaging::SW_SHOWNORMAL};
                unsafe {
                    ShellExecuteW(None, windows::core::w!("open"), &HSTRING::from(url.as_str()),
                                  None, None, SW_SHOWNORMAL);
                }
            }
            NewWindowResponse::Deny
        })
        .build()?;

    let assets = app.asset_resolver();
    window.with_webview(move |view| {
        // Register before navigating so even the initial document is local.
        unsafe {
            let web = view.controller().CoreWebView2().expect("WebView2 unavailable");
            let env = view.environment();
            web.AddWebResourceRequestedFilter(
                &HSTRING::from("https://purrvana.example/*"),
                COREWEBVIEW2_WEB_RESOURCE_CONTEXT_ALL,
            ).expect("Unable to register Purrvana assets");
            let handler = WebResourceRequestedEventHandler::create(Box::new(move |_, args| {
                let Some(args) = args else { return Ok(()) };
                let mut uri = PWSTR::null();
                args.Request()?.Uri(&mut uri)?;
                let (path, mime) = match take_pwstr(uri).as_str() {
                    HOME => ("Purrvana.html", "text/html; charset=utf-8"),
                    "https://purrvana.example/sky.png" => ("sky.png", "image/png"),
                    "https://purrvana.example/loop.ogg" => ("loop.ogg", "audio/ogg"),
                    _ => return Ok(()),
                };
                let Some(asset) = assets.get_for_scheme(path.into(), true) else { return Ok(()) };
                let stream = SHCreateMemStream(Some(asset.bytes()));
                let headers = HSTRING::from(format!("Content-Type: {mime}\r\nCache-Control: no-store"));
                let response = env.CreateWebResourceResponse(
                    stream.as_ref(), 200, &HSTRING::from("OK"), &headers,
                )?;
                args.SetResponse(&response)
            }));
            web.add_WebResourceRequested(&handler, &mut 0).expect("Cannot serve local files");
            web.Navigate(&HSTRING::from(HOME)).expect("Cannot open Purrvana");
        }
    })?;

    // Hint at lower memory usage without suspending audio or the timer.
    let target = window.clone();
    window.on_window_event(move |event| {
        if !matches!(event, WindowEvent::Resized(_)) { return; }
        let Ok(minimized) = target.is_minimized() else { return };
        let _ = target.with_webview(move |view| unsafe {
            let controller = view.controller();
            let _ = controller.SetIsVisible(!minimized);
            if let Ok(web) = controller.CoreWebView2().and_then(|w| w.cast::<ICoreWebView2_19>()) {
                let level = COREWEBVIEW2_MEMORY_USAGE_TARGET_LEVEL(i32::from(minimized));
                let _ = web.SetMemoryUsageTargetLevel(level);
            }
        });
    });
    Ok(())
}
