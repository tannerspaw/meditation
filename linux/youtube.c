// WebKit omits the Referer for non-HTTP documents such as tauri://localhost.
// Identify this WebView by its own app ID on YouTube player navigations only.
#include <webkit2/webkit-web-extension.h>

static gboolean send_request(WebKitWebPage *page, WebKitURIRequest *request,
                             WebKitURIResponse *redirect, gpointer data) {
    const char *url = webkit_uri_request_get_uri(request);
    if (url && g_str_has_prefix(url, "https://www.youtube.com/embed/")) {
        SoupMessageHeaders *headers = webkit_uri_request_get_http_headers(request);
        if (headers)
            soup_message_headers_replace(headers, "Referer", "https://com.tannerspaw.purrvana/");
    }
    return FALSE;
}

static void page_created(WebKitWebExtension *extension, WebKitWebPage *page, gpointer data) {
    g_signal_connect(page, "send-request", G_CALLBACK(send_request), NULL);
}

G_MODULE_EXPORT void webkit_web_extension_initialize(WebKitWebExtension *extension) {
    g_signal_connect(extension, "page-created", G_CALLBACK(page_created), NULL);
}
