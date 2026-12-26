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
import java.util.ArrayList;

public final class MainActivity extends Activity {
    private static final String HOME = "https://appassets.androidplatform.net/Purrvana.html";
    private static final int PICK_AUDIO = 1;
    private WebView web;
    private ValueCallback<Uri[]> pending;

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
        settings.setAllowFileAccess(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        web.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
                if (!HOME.equals(req.getUrl().toString())) return null;
                try {
                    return new WebResourceResponse("text/html", "UTF-8", getAssets().open("Purrvana.html"));
                } catch (IOException e) {
                    return new WebResourceResponse("text/plain", "UTF-8", null);
                }
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
                return req.isForMainFrame() && !HOME.equals(req.getUrl().toString());
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> result,
                                                        FileChooserParams params) {
                if (!HOME.equals(view.getUrl())) return false;
                if (pending != null) pending.onReceiveValue(null);
                pending = result;
                Intent pick = new Intent(Intent.ACTION_OPEN_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE).setType("audio/*")
                        .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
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

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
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
        web.evaluateJavascript("(function(){if(document.querySelector('dialog[open]')){closeSheet();return true;}"
                + "if(document.querySelector('#breathUI.active')){endGuide.click();return true;}return false;})()",
                handled -> { if (!"true".equals(handled)) finish(); });
    }

    @Override protected void onPause() {
        web.evaluateJavascript("if(typeof localSong!=='undefined')localSong.pause();"
                + "if(document.querySelector('#breathUI.active')&&playing)play.click();", null);
        web.onPause();
        super.onPause();
    }
    @Override protected void onResume() {
        super.onResume();
        web.onResume();
    }
    @Override protected void onDestroy() {
        if (pending != null) pending.onReceiveValue(null);
        web.destroy();
        super.onDestroy();
    }
}
