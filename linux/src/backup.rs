use std::path::{Path, PathBuf};

#[cfg(target_os = "linux")]
pub fn choose(window: &tauri::WebviewWindow, downloads: Option<&Path>) -> tauri::Result<Option<PathBuf>> {
    use gtk::prelude::*;
    let dialog = gtk::FileChooserNative::new(
        Some("Save YouTube backup"), Some(&window.gtk_window()?),
        gtk::FileChooserAction::Save, Some("Save"), Some("Cancel"),
    );
    if let Some(folder) = downloads {
        dialog.set_current_folder(folder);
    }
    dialog.set_current_name("Purrvana-YouTube.json");
    dialog.set_do_overwrite_confirmation(true);
    let filter = gtk::FileFilter::new();
    filter.set_name(Some("JSON files"));
    filter.add_pattern("*.json");
    dialog.add_filter(filter);
    Ok(if dialog.run() == gtk::ResponseType::Accept {
        dialog.filename()
    } else {
        None
    })
}

#[cfg(windows)]
pub fn choose(window: &tauri::WebviewWindow, downloads: Option<&Path>) -> Result<Option<PathBuf>, String> {
    use windows::core::{w, HSTRING};
    use windows::Win32::{
        Foundation::ERROR_CANCELLED,
        System::Com::{CoCreateInstance, CLSCTX_INPROC_SERVER},
        UI::Shell::{FileSaveDialog, IFileSaveDialog, IShellItem, SHCreateItemFromParsingName,
                    FOS_FORCEFILESYSTEM, FOS_OVERWRITEPROMPT, SIGDN_FILESYSPATH},
    };
    let owner = window.hwnd().map_err(|e| e.to_string())?;
    // Run on the STA thread that owns the WebView2 window.
    let show = || -> windows::core::Result<Option<PathBuf>> {
        unsafe {
            let dialog: IFileSaveDialog = CoCreateInstance(&FileSaveDialog, None, CLSCTX_INPROC_SERVER)?;
            dialog.SetOptions(dialog.GetOptions()? | FOS_FORCEFILESYSTEM | FOS_OVERWRITEPROMPT)?;
            dialog.SetTitle(w!("Save YouTube backup"))?;
            dialog.SetFileName(w!("Purrvana-YouTube.json"))?;
            dialog.SetDefaultExtension(w!("json"))?;
            if let Some(folder) = downloads {
                let item: windows::core::Result<IShellItem> =
                    SHCreateItemFromParsingName(&HSTRING::from(folder.as_os_str()), None);
                if let Ok(item) = item {
                    dialog.SetFolder(&item)?;
                }
            }
            if let Err(e) = dialog.Show(Some(owner)) {
                if e.code() == ERROR_CANCELLED.to_hresult() {
                    return Ok(None);
                }
                return Err(e);
            }
            let path = dialog.GetResult()?.GetDisplayName(SIGDN_FILESYSPATH)?;
            Ok(Some(webview2_com::take_pwstr(path).into()))
        }
    };
    show().map_err(|e| e.to_string())
}
