using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyVersion("2.3.0.0")]
[assembly: System.Reflection.AssemblyFileVersion("2.3.0.0")]
[assembly: System.Reflection.AssemblyProduct("Video Subtitle Extractor Raymond")]

internal static class Launcher {
    private static string Quote(string value) {
        var result = new StringBuilder("\"");
        int slashes = 0;
        foreach (char c in value) {
            if (c == '\\') { slashes++; continue; }
            result.Append('\\', slashes * (c == '"' ? 2 : 1));
            if (c == '"') result.Append('\\');
            result.Append(c); slashes = 0;
        }
        result.Append('\\', slashes * 2).Append('"');
        return result.ToString();
    }

    [STAThread]
    private static int Main(string[] args) {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string data = Environment.GetEnvironmentVariable("VSE_DATA_HOME");
        if (String.IsNullOrEmpty(data)) data = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "VideoSubtitleExtractor-Raymond");
        try {
            Directory.CreateDirectory(Path.Combine(data, "logs"));
            Directory.CreateDirectory(Path.Combine(data, "config"));
            string app = Path.Combine(root, "app");
            string runtime = Path.Combine(root, "runtime");
            bool verifyCpu = args.Length > 0 && args[0] == "--verify-cpu";
            bool verify = args.Length > 0 && (args[0] == "--verify" || verifyCpu);
            string script = Path.Combine(app, verify ? "scripts\\verify_installed.py" : "gui.py");
            var info = new ProcessStartInfo(Path.Combine(runtime, "python.exe"), Quote(script) + (verifyCpu ? " --cpu" : ""));
            info.WorkingDirectory = app;
            info.UseShellExecute = false;
            info.CreateNoWindow = true;
            info.RedirectStandardOutput = true;
            info.RedirectStandardError = true;
            info.StandardOutputEncoding = Encoding.UTF8;
            info.StandardErrorEncoding = Encoding.UTF8;
            info.EnvironmentVariables["PYTHONHOME"] = runtime;
            info.EnvironmentVariables.Remove("PYTHONPATH");
            info.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
            info.EnvironmentVariables["PYTHONUTF8"] = "1";
            info.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
            info.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
            info.EnvironmentVariables["VSE_DATA_HOME"] = data;
            info.EnvironmentVariables["PADDLE_PDX_CACHE_HOME"] = Path.Combine(data, "cache", "paddlex");
            info.EnvironmentVariables["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True";
            if (verify) info.EnvironmentVariables["QT_QPA_PLATFORM"] = "offscreen";
            string logPath = Path.Combine(data, "logs", "application.log");
            using (var log = TextWriter.Synchronized(new StreamWriter(logPath, true, Encoding.UTF8))) {
                log.WriteLine("\n=== VSE Raymond 2.3.0 " + DateTime.Now.ToString("s") + " ===");
                log.Flush();
                using (var process = new Process()) {
                    process.StartInfo = info;
                    DataReceivedEventHandler output = (sender, e) => {
                        if (e.Data != null) { log.WriteLine(e.Data); log.Flush(); }
                    };
                    process.OutputDataReceived += output;
                    process.ErrorDataReceived += output;
                    process.Start();
                    process.BeginOutputReadLine();
                    process.BeginErrorReadLine();
                    process.WaitForExit();
                    if (process.ExitCode != 0 && !verify) MessageBox.Show(
                        "The application stopped. See the log:\n" + logPath,
                        "Video Subtitle Extractor Raymond", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    return process.ExitCode;
                }
            }
        } catch (Exception error) {
            MessageBox.Show(error.Message, "Video Subtitle Extractor Raymond",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
