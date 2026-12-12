// AsalAri.exe: the CRM as a real Windows program (not a browser window).
// A WinForms window hosts Microsoft WebView2 (the Edge engine that ships with Windows 11): no address
// bar, tabs or browser menus, its own icon in the taskbar, its own profile under %USERPROFILE%\.asalari.
// By default it opens the cloud server (CloudUrl), the same data as the phone app and the website.
// With --local it uses this computer instead: before showing the app it starts PostgreSQL, the API and
// the worker (scripts\dev-services.ps1) and the site server (Vite, port 5190) when they are not running.
// Closing the window stops the site server it started; the database and API keep running.
//
// Built by desktop\build.ps1 with the C# compiler that ships with Windows (.NET Framework 4.x). The
// WebView2 SDK DLLs are embedded in the exe (one file to hand out) and unpacked on first start into
// %LOCALAPPDATA%\AsalAri\bin\<exe size>.
using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Web.WebView2.Core;
using Microsoft.Web.WebView2.WinForms;

static class Program
{
    const int SitePort = 5190;
    const string LocalUrl = "http://127.0.0.1:5190/";
    const string CloudUrl = "https://asalari.onrender.com/";
    static bool Local;
    static string SiteUrl;
    const string HealthUrl = "http://127.0.0.1:8020/health/ready";

    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr hWnd);
    [DllImport("user32.dll")] static extern bool ShowWindow(IntPtr hWnd, int cmd);
    [DllImport("user32.dll")] static extern bool SetProcessDpiAwarenessContext(IntPtr value);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)] static extern IntPtr LoadLibrary(string path);

    static readonly string[] Embedded =
        { "Microsoft.Web.WebView2.Core.dll", "Microsoft.Web.WebView2.WinForms.dll", "WebView2Loader.dll" };
    static string BinDir;

    // Unpacks the embedded WebView2 DLLs (only when missing or changed) and loads them from there.
    static void PrepareLibraries()
    {
        var asm = Assembly.GetExecutingAssembly();
        long size = new FileInfo(asm.Location).Length;
        BinDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "AsalAri\\bin\\" + size);
        Directory.CreateDirectory(BinDir);
        foreach (string name in Embedded)
        {
            using (var res = asm.GetManifestResourceStream(name))
            {
                if (res == null) continue; // built with the DLLs next to the exe instead
                string target = Path.Combine(BinDir, name);
                if (File.Exists(target) && new FileInfo(target).Length == res.Length) continue;
                string tmp = target + "." + Process.GetCurrentProcess().Id + ".tmp";
                using (var file = File.Create(tmp)) res.CopyTo(file);
                try { File.Copy(tmp, target, true); } catch (IOException) { } // another copy is using it
                File.Delete(tmp);
            }
        }
        string loader = Path.Combine(BinDir, "WebView2Loader.dll");
        if (File.Exists(loader)) LoadLibrary(loader);
        AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
        {
            string file = Path.Combine(BinDir, new AssemblyName(e.Name).Name + ".dll");
            return File.Exists(file) ? Assembly.LoadFrom(file) : null;
        };
    }

    [STAThread]
    static void Main()
    {
        try { PrepareLibraries(); }
        catch (Exception e) { Fail("Dastur fayllarini tayyorlab bo'lmadi: " + e.Message); return; }
        Run();
    }

    // Separate method: WebView2 types are touched only after the AssemblyResolve handler is in place.
    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run()
    {
        // Sharp, correctly sized page on scaled screens (125%, 150%...): per-monitor DPI awareness v2.
        // Without it Windows stretches the window and the page looks blown up and blurry.
        try { if (!SetProcessDpiAwarenessContext(new IntPtr(-4))) SetProcessDPIAware(); }
        catch { try { SetProcessDPIAware(); } catch { } }
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Local = Array.Exists(Environment.GetCommandLineArgs(), a => a == "--local");
        SiteUrl = Local ? LocalUrl : CloudUrl;
        string root = Local ? FindRoot() : "";
        if (root == null)
        {
            Fail("Loyiha papkasi topilmadi. AsalAri.exe loyihaning desktop\\dist papkasida turishi kerak.");
            return;
        }
        bool first;
        // A test run (separate profile) may run next to the user's own window.
        bool testRun = Array.Exists(Environment.GetCommandLineArgs(), a => a.StartsWith("--profile="));
        using (var mutex = new Mutex(true, testRun ? "AsalAriDesktopAppTest" : "AsalAriDesktopApp", out first))
        {
            if (!first)
            {
                BringExistingToFront();
                return;
            }
            Application.Run(new AppWindow(root));
        }
    }

    static void BringExistingToFront()
    {
        var me = Process.GetCurrentProcess();
        foreach (var p in Process.GetProcessesByName(me.ProcessName))
        {
            if (p.Id == me.Id || p.MainWindowHandle == IntPtr.Zero) continue;
            ShowWindow(p.MainWindowHandle, 9); // SW_RESTORE
            SetForegroundWindow(p.MainWindowHandle);
        }
    }

    sealed class AppWindow : Form
    {
        readonly string root;
        readonly WebView2 web = new WebView2();
        readonly Panel splash = new Panel();
        readonly Label status = new Label();
        Process vite;

        public AppWindow(string root)
        {
            this.root = root;
            Text = "AsalAri Pro";
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
            BackColor = Color.FromArgb(28, 20, 8);
            MinimumSize = new Size(1000, 640);
            Size = new Size(1366, 820);
            StartPosition = FormStartPosition.CenterScreen;
            WindowState = FormWindowState.Maximized;

            web.Dock = DockStyle.Fill;
            web.DefaultBackgroundColor = Color.FromArgb(28, 20, 8);
            web.Visible = false;
            Controls.Add(web);

            BuildSplash();
            Controls.Add(splash);
            splash.BringToFront();

            Shown += delegate
            {
                if (Local) new Thread(StartServices) { IsBackground = true }.Start();
                else
                {
                    Say("Serverga ulanmoqda...");
                    InitWebView();
                }
            };
            FormClosed += delegate { StopQuietly(vite); };
        }

        void BuildSplash()
        {
            splash.Dock = DockStyle.Fill;
            splash.BackColor = Color.FromArgb(28, 20, 8);
            var logo = new PictureBox { Size = new Size(96, 96), SizeMode = PictureBoxSizeMode.Zoom, BackColor = Color.Transparent };
            try { logo.Image = Icon.ExtractAssociatedIcon(Application.ExecutablePath).ToBitmap(); } catch { }
            var title = new Label
            {
                Text = "AsalAri Pro",
                ForeColor = Color.FromArgb(240, 160, 32),
                Font = new Font("Segoe UI", 30, FontStyle.Bold),
                AutoSize = true,
                BackColor = Color.Transparent,
            };
            status.Text = "Ishga tushirilmoqda...";
            status.ForeColor = Color.FromArgb(201, 185, 156);
            status.Font = new Font("Segoe UI", 12);
            status.AutoSize = true;
            status.BackColor = Color.Transparent;
            splash.Controls.Add(logo);
            splash.Controls.Add(title);
            splash.Controls.Add(status);
            splash.Resize += delegate
            {
                int cx = splash.ClientSize.Width / 2, cy = splash.ClientSize.Height / 2;
                logo.Location = new Point(cx - logo.Width / 2, cy - 130);
                title.Location = new Point(cx - title.PreferredWidth / 2, cy - 20);
                status.Location = new Point(cx - status.PreferredWidth / 2, cy + 45);
            };
        }

        void Say(string text)
        {
            BeginInvoke((Action)delegate
            {
                status.Text = text;
                status.Left = splash.ClientSize.Width / 2 - status.PreferredWidth / 2;
            });
        }

        void Abort(string message)
        {
            BeginInvoke((Action)delegate
            {
                MessageBox.Show(this, message, "AsalAri Pro", MessageBoxButtons.OK, MessageBoxIcon.Error);
                Close();
            });
        }

        void StartServices()
        {
            try
            {
                if (!ApiReady())
                {
                    Say("Baza va server ishga tushirilmoqda...");
                    var ps = Start("powershell.exe",
                        "-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File \"" +
                        Path.Combine(root, "scripts\\dev-services.ps1") + "\" start", root);
                    ps.WaitForExit(180000);
                    if (!WaitFor(ApiReady, 60))
                    {
                        Abort("Server ishga tushmadi.\nJurnal: %USERPROFILE%\\.asalari\\logs");
                        return;
                    }
                }
                if (!PortOpen(SitePort))
                {
                    Say("Ilova tayyorlanmoqda...");
                    string frontend = Path.Combine(root, "frontend");
                    string viteJs = Path.Combine(frontend, "node_modules\\vite\\bin\\vite.js");
                    if (!File.Exists(viteJs))
                    {
                        Abort("frontend\\node_modules topilmadi. Avval frontend papkasida \"npm install\" ni ishga tushiring.");
                        return;
                    }
                    vite = Start(FindNode(), "\"" + viteJs + "\"", frontend);
                    if (!WaitFor(() => PortOpen(SitePort), 90))
                    {
                        Abort("Ilova serveri ishga tushmadi (port 5190).");
                        return;
                    }
                }
                Say("Ochilmoqda...");
                BeginInvoke((Action)InitWebView);
            }
            catch (Exception e)
            {
                Abort("Kutilmagan xato: " + e.Message);
            }
        }

        async void InitWebView()
        {
            try
            {
                // Test options (not used normally): --profile=<folder> keeps the user's own sign-in untouched,
                // --debug-port=<n> lets automated tests drive the page (Chrome DevTools Protocol).
                string data = Arg("--profile=") ??
                    Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".asalari\\webview2");
                var options = new CoreWebView2EnvironmentOptions();
                string port = Arg("--debug-port=");
                if (port != null) options.AdditionalBrowserArguments = "--remote-debugging-port=" + port;
                var env = await CoreWebView2Environment.CreateAsync(null, data, options);
                await web.EnsureCoreWebView2Async(env);
            }
            catch (Exception e)
            {
                MessageBox.Show(this,
                    "Microsoft Edge WebView2 topilmadi yoki ishga tushmadi.\n" +
                    "O'rnating: https://go.microsoft.com/fwlink/p/?LinkId=2124703\n\n" + e.Message,
                    "AsalAri Pro", MessageBoxButtons.OK, MessageBoxIcon.Error);
                Close();
                return;
            }
            var core = web.CoreWebView2;
            var settings = core.Settings;
            settings.AreDevToolsEnabled = false;          // no F12 / "Inspect"
            settings.IsStatusBarEnabled = false;          // no URL bubble in the corner
            settings.IsGeneralAutofillEnabled = false;
            settings.IsPasswordAutosaveEnabled = false;   // no "save password" browser prompt
            settings.AreBrowserAcceleratorKeysEnabled = true; // F5, Ctrl+F, Ctrl+P keep working
            // Links to other sites (e.g. a map) open in the normal browser, not inside the app.
            core.NewWindowRequested += (s, e) =>
            {
                e.Handled = true;
                OpenExternal(e.Uri);
            };
            core.NavigationStarting += (s, e) =>
            {
                if (!e.Uri.StartsWith(SiteUrl, StringComparison.OrdinalIgnoreCase) && !e.Uri.StartsWith("about:") &&
                    !e.Uri.StartsWith("data:"))
                {
                    e.Cancel = true;
                    OpenExternal(e.Uri);
                }
            };
            core.NavigationCompleted += (s, e) =>
            {
                if (!e.IsSuccess && !Local && core.Source.StartsWith(SiteUrl, StringComparison.OrdinalIgnoreCase))
                    core.NavigateToString(OfflinePage());
                web.Visible = true;
                splash.Visible = false;
            };
            core.ProcessFailed += delegate { core.Reload(); };
            core.Navigate(SiteUrl);
        }

        // The cloud server is unreachable (no internet): a page with a retry button instead of an error.
        static string OfflinePage()
        {
            return "<!doctype html><meta charset='utf-8'><body style='margin:0;height:100vh;display:grid;" +
                "place-content:center;gap:18px;background:#1c1408;color:#fbf3e4;font-family:Segoe UI,sans-serif;" +
                "text-align:center'><h1 style='margin:0;color:#f0a020'>Serverga ulanmadi</h1>" +
                "<p style='color:#c9b99c;margin:0'>Internet borligini tekshiring. Server uzoq ishlatilmagan bo'lsa, " +
                "uyg'onishi uchun bir daqiqa kerak.</p><button onclick=\"location.href='" + SiteUrl + "'\" " +
                "style='margin:8px auto 0;padding:14px 34px;border:0;border-radius:999px;background:#f0a020;" +
                "color:#1c1408;font-size:17px;font-weight:700;cursor:pointer'>Qayta urinish</button></body>";
        }

        static string Arg(string prefix)
        {
            foreach (string a in Environment.GetCommandLineArgs())
                if (a.StartsWith(prefix, StringComparison.OrdinalIgnoreCase)) return a.Substring(prefix.Length).Trim('"');
            return null;
        }

        static void OpenExternal(string uri)
        {
            try
            {
                if (uri.StartsWith("http://") || uri.StartsWith("https://") || uri.StartsWith("mailto:") || uri.StartsWith("tel:"))
                    Process.Start(new ProcessStartInfo(uri) { UseShellExecute = true });
            }
            catch { }
        }
    }

    // ---- helpers ---------------------------------------------------------------------------------

    static Process Start(string file, string args, string dir)
    {
        var info = new ProcessStartInfo(file, args);
        info.WorkingDirectory = dir;
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.WindowStyle = ProcessWindowStyle.Hidden;
        return Process.Start(info);
    }

    static bool ApiReady()
    {
        try
        {
            var req = (HttpWebRequest)WebRequest.Create(HealthUrl);
            req.Timeout = 2000;
            req.Proxy = null;
            using (var res = (HttpWebResponse)req.GetResponse())
            using (var reader = new StreamReader(res.GetResponseStream()))
                return res.StatusCode == HttpStatusCode.OK && reader.ReadToEnd().Contains("ready");
        }
        catch { return false; }
    }

    static bool PortOpen(int port)
    {
        try
        {
            using (var c = new TcpClient())
            {
                var r = c.BeginConnect("127.0.0.1", port, null, null);
                bool ok = r.AsyncWaitHandle.WaitOne(500) && c.Connected;
                if (ok) c.EndConnect(r);
                return ok;
            }
        }
        catch { return false; }
    }

    static bool WaitFor(Func<bool> check, int seconds)
    {
        for (int i = 0; i < seconds * 2; i++)
        {
            if (check()) return true;
            Thread.Sleep(500);
        }
        return check();
    }

    static string FindRoot()
    {
        var dir = new DirectoryInfo(AppDomain.CurrentDomain.BaseDirectory);
        for (; dir != null; dir = dir.Parent)
        {
            if (File.Exists(Path.Combine(dir.FullName, "scripts\\dev-services.ps1")) &&
                Directory.Exists(Path.Combine(dir.FullName, "frontend")))
                return dir.FullName;
        }
        return null;
    }

    static string FindNode()
    {
        foreach (string dir in (Environment.GetEnvironmentVariable("PATH") ?? "").Split(';'))
        {
            try
            {
                string p = Path.Combine(dir.Trim(), "node.exe");
                if (File.Exists(p)) return p;
            }
            catch { }
        }
        return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFiles), "nodejs\\node.exe");
    }

    static void StopQuietly(Process p)
    {
        try { if (p != null && !p.HasExited) p.Kill(); } catch { }
    }

    static void Fail(string message)
    {
        MessageBox.Show(message, "AsalAri Pro", MessageBoxButtons.OK, MessageBoxIcon.Error);
    }
}
