using System;
using System.Drawing;
using System.IO;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

sealed class Purrvana : Form
{
    const string Origin = "https://purrvana.example/";
    const string Home = Origin + "Purrvana.html";
    readonly WebView2 browser = new WebView2 { Dock = DockStyle.Fill };

    [STAThread]
    static void Main()
    {
        Application.SetHighDpiMode(HighDpiMode.PerMonitorV2);
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Purrvana());
    }

    Purrvana()
    {
        Text = "Purrvana";
        Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        StartPosition = FormStartPosition.CenterScreen;
        browser.DefaultBackgroundColor = Color.FromArgb(19, 29, 25);
        Controls.Add(browser);
    }

    protected override void OnLoad(EventArgs e)
    {
        base.OnLoad(e);
        // Size the viewport at the current display scale, then fit the frame too.
        var area = Screen.FromControl(this).WorkingArea;
        ClientSize = LogicalToDeviceUnits(new Size(390, 844));
        Size = new Size(Math.Min(Width, area.Width), Math.Min(Height, area.Height));
        CenterToScreen();
    }

    protected override async void OnShown(EventArgs e)
    {
        base.OnShown(e);
        try
        {
            var profile = Path.Combine(Environment.GetFolderPath(
                Environment.SpecialFolder.LocalApplicationData), "Purrvana", "WebView2");
            browser.CreationProperties = new CoreWebView2CreationProperties
            {
                UserDataFolder = profile
            };
            await browser.EnsureCoreWebView2Async();
            if (IsDisposed) return;

            // Give IndexedDB and embedded video a stable HTTPS origin.
            var web = browser.CoreWebView2;
            void Serve(string name, string mime)
            {
                string uri = Origin + name;
                web.AddWebResourceRequestedFilter(uri, CoreWebView2WebResourceContext.All,
                    CoreWebView2WebResourceRequestSourceKinds.Document);
                web.WebResourceRequested += (sender, args) =>
                {
                    if (args.Request.Uri != uri) return;
                    var data = typeof(Purrvana).Assembly.GetManifestResourceStream(name);
                    args.Response = web.Environment.CreateWebResourceResponse(data, 200, "OK",
                        "Content-Type: " + mime + "\r\nCache-Control: no-store");
                };
            }
            Serve("Purrvana.html", "text/html; charset=utf-8");
            Serve("sky.png", "image/png");
            Serve("loop.ogg", "audio/ogg");

            // Keep audio and timer scheduling alive while minimizing graphics work.
            void UpdateVisibility()
            {
                bool minimized = WindowState == FormWindowState.Minimized;
                if (browser.Visible == !minimized) return;
                browser.Visible = !minimized;
                try
                {
                    web.MemoryUsageTargetLevel = minimized
                        ? CoreWebView2MemoryUsageTargetLevel.Low
                        : CoreWebView2MemoryUsageTargetLevel.Normal;
                }
                catch (NotImplementedException) { /* Older WebView2 runtime. */ }
            }
            Resize += (_, _) => UpdateVisibility();
            UpdateVisibility();
            web.NavigationStarting += (sender, args) => args.Cancel = args.Uri != Home;
            web.NewWindowRequested += (sender, args) =>
            {
                args.Handled = true;
                if (!args.IsUserInitiated || args.Uri != "https://github.com/tannerspaw") return;
                try
                {
                    System.Diagnostics.Process.Start(new System.Diagnostics.ProcessStartInfo(args.Uri)
                        { UseShellExecute = true });
                }
                catch (System.ComponentModel.Win32Exception)
                {
                    MessageBox.Show(this, "No browser available.", Text);
                }
            };
            web.Navigate(Home);
        }
        catch (Exception error)
        {
            if (IsDisposed) return;
            MessageBox.Show(this, "Purrvana could not start. Check that the Microsoft Edge " +
                "WebView2 Runtime is installed.\n\n" + error.Message, Text,
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            Close();
        }
    }
}
