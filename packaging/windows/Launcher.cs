using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Windows.Forms;

[assembly: System.Reflection.AssemblyVersion("2.3.3.0")]
[assembly: System.Reflection.AssemblyFileVersion("2.3.3.0")]
[assembly: System.Reflection.AssemblyProduct("Video Subtitle Extractor Raymond")]

internal static class Launcher {
    private static ProcessStartInfo PythonInfo(string python, string arguments, string app) {
        var info = new ProcessStartInfo(python, arguments);
        info.WorkingDirectory = app;
        info.UseShellExecute = false;
        info.CreateNoWindow = true;
        info.RedirectStandardOutput = true;
        info.RedirectStandardError = true;
        info.StandardOutputEncoding = Encoding.UTF8;
        info.StandardErrorEncoding = Encoding.UTF8;
        info.EnvironmentVariables.Remove("PYTHONHOME");
        info.EnvironmentVariables.Remove("PYTHONPATH");
        info.EnvironmentVariables["PYTHONNOUSERSITE"] = "1";
        info.EnvironmentVariables["PYTHONUTF8"] = "1";
        info.EnvironmentVariables["PYTHONUNBUFFERED"] = "1";
        info.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        return info;
    }

    private static string CheckRuntime(string python, string app) {
        if (String.IsNullOrWhiteSpace(python) || !File.Exists(python)) return "Python executable not found.";
        using (var process = new Process()) {
            process.StartInfo = PythonInfo(python, Quote(Path.Combine(app, "scripts", "check_runtime.py")), app);
            process.Start();
            if (!process.WaitForExit(15000)) {
                process.Kill();
                return "Environment check timed out.";
            }
            string output = process.StandardOutput.ReadToEnd() + process.StandardError.ReadToEnd();
            return process.ExitCode == 0 ? null : output;
        }
    }

    private static string ChooseRuntime(string root, string app, string profile, bool verify) {
#if BUNDLED_CPU
        string bundled = Path.Combine(root, "runtime", "python.exe");
        string bundledError = CheckRuntime(bundled, app);
        if (bundledError != null) throw new InvalidOperationException("CPU environment damaged or missing. Reinstall the CPU edition.\n" + bundledError);
        return bundled;
#else
        string selected = Environment.GetEnvironmentVariable("VSE_PYTHON_EXE");
        if (String.IsNullOrEmpty(selected) && File.Exists(profile)) selected = File.ReadAllText(profile, Encoding.UTF8).Trim();
        if (!String.IsNullOrEmpty(selected) && CheckRuntime(selected, app) == null) return selected;
        foreach (string candidate in new string[] { Path.Combine(root, "runtime", "python.exe"),
                                                   Path.Combine(root, "runtime", "Scripts", "python.exe") }) {
            if (File.Exists(candidate) && CheckRuntime(candidate, app) == null) return candidate;
        }
        if (verify) throw new InvalidOperationException("No compatible recognition environment configured.");
        MessageBox.Show("这是本体版，不包含 Python、Paddle 或 CUDA 运行库，也不会自动下载。\n请选择已安装所需依赖的 Python 环境；多个兼容的软件可以共用该环境。",
            "选择已有识别环境", MessageBoxButtons.OK, MessageBoxIcon.Information);
        using (var dialog = new OpenFileDialog()) {
            dialog.Title = "选择已有识别环境中的 python.exe";
            dialog.Filter = "Python executable|python.exe;pythonw.exe|Executable files|*.exe";
            dialog.CheckFileExists = true;
            while (dialog.ShowDialog() == DialogResult.OK) {
                string error = CheckRuntime(dialog.FileName, app);
                if (error == null) {
                    File.WriteAllText(profile, dialog.FileName, new UTF8Encoding(false));
                    return dialog.FileName;
                }
                MessageBox.Show("该环境不满足识别要求：\n" + error, "请选择兼容环境", MessageBoxButtons.OK, MessageBoxIcon.Warning);
            }
        }
        return null;
#endif
    }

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
#if BUNDLED_CPU
            "VideoSubtitleExtractor-Raymond-CPU");
#else
            "VideoSubtitleExtractor-Raymond");
#endif
        bool verifyCpu = args.Length > 0 && args[0] == "--verify-cpu";
        bool verify = args.Length > 0 && (args[0] == "--verify" || verifyCpu);
        try {
            Directory.CreateDirectory(Path.Combine(data, "logs"));
            Directory.CreateDirectory(Path.Combine(data, "config"));
            string app = Path.Combine(root, "app");
            if (!Directory.Exists(app) && File.Exists(Path.Combine(root, "gui.py"))) app = root;
            string profile = Path.Combine(data, "config", "runtime-path.txt");
            if (args.Length == 2 && args[0] == "--set-python") {
                string error = CheckRuntime(args[1], app);
                if (error != null) return 2;
                File.WriteAllText(profile, args[1], new UTF8Encoding(false));
                return 0;
            }
            string python = ChooseRuntime(root, app, profile, verify);
            if (python == null) return 2;
            string script = Path.Combine(app, verify ? "scripts\\verify_installed.py" : "gui.py");
            var info = PythonInfo(python, Quote(script) + (verifyCpu ? " --cpu" : ""), app);
            info.EnvironmentVariables["VSE_DATA_HOME"] = data;
            info.EnvironmentVariables["PADDLE_PDX_CACHE_HOME"] = Path.Combine(data, "cache", "paddlex");
            info.EnvironmentVariables["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True";
#if BUNDLED_CPU
            info.EnvironmentVariables["VSE_BUNDLED_CPU"] = "1";
#endif
            if (verify) info.EnvironmentVariables["QT_QPA_PLATFORM"] = "offscreen";
            string logPath = Path.Combine(data, "logs", "application.log");
            using (var log = TextWriter.Synchronized(new StreamWriter(logPath, true, Encoding.UTF8))) {
                log.WriteLine("\n=== VSE Raymond 2.3.3 " + DateTime.Now.ToString("s") + " ===");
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
            if (!verify) MessageBox.Show(error.Message, "Video Subtitle Extractor Raymond",
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
