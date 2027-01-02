package com.tannerspaw.purrvana;

import android.app.Activity;
import android.content.Intent;
import android.content.ActivityNotFoundException;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.*;
import java.io.IOException;
import java.net.HttpURLConnection;
import java.net.URL;
import java.util.ArrayList;

public final class MainActivity extends Activity {
    private static final String HOME = "https://appassets.androidplatform.net/Purrvana.html";
    private static final String PROFILE = "https://github.com/tannerspaw";
    private static final int PICK_AUDIO = 1, SAVE_LINKS = 2;
    private String pendingBackup;
    private WebView web;
    private ValueCallback<Uri[]> pending;
    private WebMessagePort screenPort;
    private boolean resumed, sessionActive;

    private void updateScreen() {
        getWindow().getDecorView().setKeepScreenOn(resumed && sessionActive);
    }

    private void disconnectScreenPort() {
        if (screenPort != null) screenPort.close();
        screenPort = null;
        sessionActive = false;
        updateScreen();
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        web = new WebView(this);
        web.setBackgroundColor(0xff131d19);
        android.widget.FrameLayout frame = new android.widget.FrameLayout(this);
        frame.addView(web, android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.ViewGroup.LayoutParams.MATCH_PARENT);
        if (Build.VERSION.SDK_INT >= 35) {
            frame.setOnApplyWindowInsetsListener((v, insets) -> {
                android.graphics.Insets bars = insets.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(bars.left, bars.top, bars.right, bars.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(frame);
        WebSettings settings = web.getSettings();
        // Honor the HTML device-width viewport at the current Android display density.
        settings.setUseWideViewPort(true);
        settings.setLoadWithOverviewMode(true);
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        // The Play tap happens in the parent page, outside the YouTube frame.
        settings.setMediaPlaybackRequiresUserGesture(false);
        settings.setAllowFileAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient() {
            @Override public void onPageStarted(WebView view, String url, android.graphics.Bitmap icon) {
                disconnectScreenPort();
            }

            @Override public void onPageFinished(WebView view, String url) {
                if (!HOME.equals(url) || screenPort != null) return;
                // Give only the bundled top-level page a channel, never embedded players.
                WebMessagePort[] pair = view.createWebMessageChannel();
                screenPort = pair[0];
                screenPort.setWebMessageCallback(new WebMessagePort.WebMessageCallback() {
                    @Override public void onMessage(WebMessagePort port, WebMessage message) {
                        if (pair[0] != screenPort) return;
                        String value = message.getData();
                        if (value != null && value.startsWith("backup:")) {
                            saveLinks(value.substring(7));
                            return;
                        }
                        sessionActive = "active".equals(value);
                        updateScreen();
                    }
                });
                view.postWebMessage(new WebMessage("purrvana-screen", new WebMessagePort[]{pair[1]}),
                        Uri.parse("https://appassets.androidplatform.net"));
            }

            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                String url = req.getUrl().toString();
                String prefix = "https://appassets.androidplatform.net/metadata/";
                if (url.startsWith(prefix)) return videoMetadata(url.substring(prefix.length()));
                boolean audio = "https://appassets.androidplatform.net/loop.ogg".equals(url);
                if (!HOME.equals(url) && !audio) return null;
                try {
                    if (audio) return new WebResourceResponse("audio/ogg", null, getAssets().open("loop.ogg"));
                    return new WebResourceResponse("text/html", "UTF-8", getAssets().open("Purrvana.html"));
                } catch (IOException e) {
                    return new WebResourceResponse("text/plain", "UTF-8", null);
                }
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                if (!req.isForMainFrame()) return false;
                if (req.hasGesture() && HOME.equals(view.getUrl()) && PROFILE.equals(req.getUrl().toString())) {
                    openBrowser();
                }
                return !HOME.equals(req.getUrl().toString());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> result,
                                                        FileChooserParams params) {
                if (!HOME.equals(view.getUrl())) return false;
                if (pending != null) pending.onReceiveValue(null);
                pending = result;
                boolean multiple = params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE;
                Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE).setType(multiple ? "audio/*" : "*/*")
                        .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, multiple);
                try {
                    startActivityForResult(pick, PICK_AUDIO);
                } catch (ActivityNotFoundException e) {
                    pending.onReceiveValue(null);
                    pending = null;
                }
                return true;
            }
        });
        web.loadUrl(HOME);
    }

    private void openBrowser() {
        // Resolve a generic HTTPS address first so GitHub app links cannot
        // claim this request. The probe is never opened.
        Intent probe = new Intent(Intent.ACTION_VIEW, Uri.parse("https://example.invalid/"))
                .addCategory(Intent.CATEGORY_BROWSABLE);
        android.content.pm.PackageManager pm = getPackageManager();
        android.content.ComponentName preferred = probe.resolveActivity(pm);
        ArrayList<Intent> browsers = new ArrayList<>();
        try {
            for (android.content.pm.ResolveInfo info : pm.queryIntentActivities(probe, android.content.pm.PackageManager.MATCH_DEFAULT_ONLY)) {
                if (!info.activityInfo.exported) continue;
                Intent open = new Intent(probe).setData(Uri.parse(PROFILE))
                        .setClassName(info.activityInfo.packageName, info.activityInfo.name);
                if (open.getComponent().equals(preferred)) {
                    startActivity(open);
                    return;
                }
                browsers.add(open);
            }
            if (!browsers.isEmpty()) {
                Intent chooser = Intent.createChooser(browsers.remove(0), "Open in browser");
                chooser.putExtra(Intent.EXTRA_INITIAL_INTENTS, browsers.toArray(new Intent[0]));
                startActivity(chooser);
                return;
            }
        } catch (ActivityNotFoundException | SecurityException ignored) {}
        android.widget.Toast.makeText(this, "No browser available", android.widget.Toast.LENGTH_SHORT).show();
    }

    // WebView runs shouldInterceptRequest off the UI thread. Only resolve a
    // validated video ID at the fixed YouTube endpoint, never a supplied URL.
    private WebResourceResponse videoMetadata(String id) {
        WebResourceResponse missing = new WebResourceResponse("application/json", "UTF-8", null);
        if (!id.matches("[a-zA-Z0-9_-]{11}")) return missing;
        HttpURLConnection request = null;
        try {
            URL endpoint = new URL("https://www.youtube.com/oembed?format=json&url="
                    + Uri.encode("https://www.youtube.com/watch?v=" + id));
            request = (HttpURLConnection) endpoint.openConnection();
            request.setInstanceFollowRedirects(false);
            request.setConnectTimeout(3500);
            request.setReadTimeout(4000);
            if (request.getResponseCode() == 200) {
                return new WebResourceResponse("application/json", "UTF-8", request.getInputStream());
            }
        } catch (IOException ignored) {
            // The embed can still supply a title after playback starts.
        }
        if (request != null) request.disconnect();
        return missing;
    }

    private void backupStatus(String status) {
        if (screenPort != null) screenPort.postMessage(new WebMessage(status));
    }

    private void saveLinks(String json) {
        if (pendingBackup != null) return;
        pendingBackup = json;
        Intent save = new Intent(Intent.ACTION_CREATE_DOCUMENT)
                .addCategory(Intent.CATEGORY_OPENABLE).setType("application/json")
                .putExtra(Intent.EXTRA_TITLE, "Purrvana-YouTube.json");
        try {
            startActivityForResult(save, SAVE_LINKS);
        } catch (ActivityNotFoundException e) {
            pendingBackup = null;
            backupStatus("Could not open the file picker.");
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        if (request == SAVE_LINKS) {
            String json = pendingBackup;
            pendingBackup = null;
            Uri uri = data == null ? null : data.getData();
            if (result != RESULT_OK || uri == null || !"content".equals(uri.getScheme()) || json == null) {
                backupStatus("Backup canceled.");
                return;
            }
            new Thread(() -> {
                try (java.io.OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
                    if (out == null) throw new IOException("No output stream");
                    out.write(json.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                } catch (IOException | SecurityException e) {
                    runOnUiThread(() -> backupStatus("Could not save backup. Try another location."));
                    return;
                }
                runOnUiThread(() -> backupStatus("YouTube backup saved."));
            }).start();
            return;
        }
        if (request != PICK_AUDIO || pending == null) return;
        ArrayList<Uri> files = new ArrayList<>();
        if (result == RESULT_OK && data != null) {
            if (data.getClipData() == null) files.add(data.getData());
            else for (int i = 0; i < data.getClipData().getItemCount(); i++)
                files.add(data.getClipData().getItemAt(i).getUri());
        }
        files.removeIf(uri -> uri == null || !"content".equals(uri.getScheme()));
        pending.onReceiveValue(files.isEmpty() ? null : files.toArray(new Uri[0]));
        pending = null;
    }

    @Override public void onBackPressed() {
        web.evaluateJavascript("(function(){"
                + "if(document.querySelector('#playerBox[open] #librarySearch:not([hidden])')){setSearch(false);return true;}"
                + "if(document.querySelector('dialog[open]')){closeSheet();return true;}"
                + "if(document.querySelector('#breathUI.active')){endGuide.click();return true;}return false;})()",
                handled -> { if (!"true".equals(handled)) finish(); });
    }

    @Override protected void onPause() {
        resumed = false;
        updateScreen();
        web.evaluateJavascript("if(typeof localSong!=='undefined')localSong.pause();"
                + "if(document.querySelector('#breathUI.active')&&playing)play.click();", null);
        web.onPause();
        super.onPause();
    }
    @Override protected void onResume() {
        super.onResume();
        web.onResume();
        resumed = true;
        updateScreen();
    }
    @Override protected void onDestroy() {
        if (pending != null) pending.onReceiveValue(null);
        disconnectScreenPort();
        web.destroy();
        super.onDestroy();
    }
}
