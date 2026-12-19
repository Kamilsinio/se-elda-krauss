using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

internal static class Program
{
    [STAThread]
    private static void Main(string[] args)
    {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new CompilerWindow(args));
    }
}

internal sealed class CompilerWindow : Form
{
    private readonly string directory = AppDomain.CurrentDomain.BaseDirectory;
    private readonly Button select = new Button();
    private readonly Label status = new Label();
    private readonly TextBox output = new TextBox();
    private bool busy;

    public CompilerWindow(string[] args)
    {
        Text = "FANUC | Kompilacja LS do TP";
        StartPosition = FormStartPosition.CenterScreen;
        MinimumSize = new Size(640, 380);
        Size = new Size(800, 480);

        select.Text = "Wybierz pliki LS...";
        select.AutoSize = true;
        select.Click += async (sender, e) => await ChooseFiles();
        status.Text = "Gotowy do kompilacji.";
        status.AutoSize = true;
        status.Padding = new Padding(6);
        output.Multiline = true;
        output.ReadOnly = true;
        output.ScrollBars = ScrollBars.Both;
        output.WordWrap = false;
        output.Dock = DockStyle.Fill;
        output.Font = new Font("Consolas", 10);

        var header = new FlowLayoutPanel { Dock = DockStyle.Top, AutoSize = true, Padding = new Padding(8) };
        header.Controls.Add(select);
        header.Controls.Add(status);
        Controls.Add(output);
        Controls.Add(header);
        AllowDrop = true;
        DragEnter += (sender, e) =>
        {
            e.Effect = !busy && e.Data.GetDataPresent(DataFormats.FileDrop) ? DragDropEffects.Copy : DragDropEffects.None;
        };
        DragDrop += async (sender, e) =>
        {
            if (!busy)
                await CompileFiles((string[])e.Data.GetData(DataFormats.FileDrop));
        };
        FormClosing += (sender, e) =>
        {
            if (busy && e.CloseReason == CloseReason.UserClosing)
            {
                e.Cancel = true;
                status.Text = "Trwa kompilacja. Poczekaj na jej zakończenie.";
            }
        };
        Shown += async (sender, e) =>
        {
            if (args.Length != 0)
            {
                string joined = string.Join(" ", args);
                await CompileFiles(args.Length > 1 && File.Exists(joined) ? new[] { joined } : args);
            }
            else
                await ChooseFiles();
        };
    }

    private async Task ChooseFiles()
    {
        using (var dialog = new OpenFileDialog())
        {
            dialog.Title = "Wybierz programy FANUC do kompilacji";
            dialog.Filter = "Programy FANUC (*.LS)|*.LS";
            dialog.InitialDirectory = directory;
            dialog.Multiselect = true;
            if (dialog.ShowDialog(this) == DialogResult.OK)
                await CompileFiles(dialog.FileNames);
        }
    }

    private async Task CompileFiles(string[] files)
    {
        if (busy)
            return;
        busy = true;
        select.Enabled = false;
        var compiler = new FanucCompiler(directory, AppendLog);
        int successful = 0;
        try
        {
            foreach (string file in files)
            {
                try
                {
                    if (!File.Exists(file) || !string.Equals(Path.GetExtension(file), ".LS", StringComparison.OrdinalIgnoreCase))
                        throw new IOException("Wybierz istniejący plik LS.");

                    string target = Path.ChangeExtension(Path.GetFullPath(file), ".TP");
                    bool replace = File.Exists(target);
                    if (replace && MessageBox.Show(this, "Nadpisać plik?\n" + target,
                        "Istniejący TP", MessageBoxButtons.YesNo, MessageBoxIcon.Question) != DialogResult.Yes)
                    {
                        AppendLog("Pominięto " + file);
                        continue;
                    }
                    status.Text = "Kompilacja " + Path.GetFileName(file) + " (uruchamianie może potrwać minutę)";
                    await Task.Run(() => compiler.Compile(file, replace));
                    successful++;
                }
                catch (Exception error)
                {
                    AppendLog("BŁĄD " + error.Message);
                }
            }
        }
        finally
        {
            status.Text = string.Format("Zakończono: {0}/{1} plików.", successful, files.Length);
            AppendLog(status.Text);
            busy = false;
            select.Enabled = true;
        }
    }

    private void AppendLog(string message)
    {
        if (InvokeRequired)
        {
            BeginInvoke(new Action<string>(AppendLog), message);
            return;
        }
        string line = DateTime.Now.ToString("HH:mm:ss") + "  " + message;
        output.AppendText(line + Environment.NewLine);
        try
        {
            File.AppendAllText(Path.Combine(directory, "Kompiluj-LS.log"), line + Environment.NewLine, Encoding.UTF8);
        }
        catch (IOException)
        {
            // Wynik kompilacji pozostaje widoczny w oknie również przy braku dostępu do pliku logu.
        }
        catch (UnauthorizedAccessException)
        {
        }
    }
}

internal sealed class FanucCompiler
{
    private readonly string config;
    private readonly string executable;
    private readonly Action<string> log;

    public FanucCompiler(string directory, Action<string> log)
    {
        config = Path.Combine(directory, "robot.ini");
        executable = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ProgramFilesX86),
            @"FANUC\WinOLPC\bin\maketp.exe");
        this.log = log;
    }

    public void Compile(string input, bool replace)
    {
        string source = Path.GetFullPath(input);
        string target = Path.ChangeExtension(source, ".TP");
        if (!File.Exists(executable))
            throw new FileNotFoundException("Brak MakeTP.", executable);
        if (!File.Exists(config))
            throw new FileNotFoundException("Umieść robot.ini obok Kompiluj-LS.exe.", config);
        if (Directory.Exists(target))
            throw new IOException("Ścieżka docelowa jest folderem: " + target);

        string outputSetting = File.ReadLines(config).FirstOrDefault(line => line.StartsWith("Output=", StringComparison.OrdinalIgnoreCase));
        if (outputSetting == null)
            throw new IOException("Brak ustawienia Output w robot.ini.");
        string stage = Path.GetFullPath(outputSetting.Substring("Output=".Length).Trim());
        if (string.Equals(Path.GetDirectoryName(source), stage.TrimEnd('\\'), StringComparison.OrdinalIgnoreCase))
            throw new IOException("Wybierz LS z katalogu projektu, spoza katalogu roboczego WinOLPC.");

        Directory.CreateDirectory(stage);
        string stagedLs = Path.Combine(stage, Path.GetFileName(source));
        string stagedTp = Path.ChangeExtension(stagedLs, ".TP");
        string candidate = Path.Combine(Path.GetDirectoryName(source), ".maketp-" + Guid.NewGuid().ToString("N") + ".TP");

        using (var stageLock = new FileStream(Path.Combine(stage, "_maketp.lock"), FileMode.OpenOrCreate, FileAccess.ReadWrite, FileShare.None))
        {
            if (Process.GetProcessesByName("maketp").Length != 0)
                throw new IOException("MakeTP jest już uruchomiony. Poczekaj na poprzednią kompilację.");

            ArchiveLeftover(stagedLs, stage);
            ArchiveLeftover(stagedTp, stage);
            try
            {
                log("Kompilacja " + source);
                log("Uruchamiam MakeTP i sterownik wirtualny. Poczekaj na wynik.");
                var start = new ProcessStartInfo
                {
                    FileName = executable,
                    Arguments = Quote(source) + " " + Quote(candidate) + " /config " + Quote(config),
                    WorkingDirectory = Path.GetDirectoryName(config),
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true
                };
                using (var process = new Process())
                {
                    process.StartInfo = start;
                    process.OutputDataReceived += (sender, e) => { if (!string.IsNullOrEmpty(e.Data)) log(e.Data); };
                    process.ErrorDataReceived += (sender, e) => { if (!string.IsNullOrEmpty(e.Data)) log(e.Data); };
                    process.Start();
                    process.BeginOutputReadLine();
                    process.BeginErrorReadLine();
                    if (!process.WaitForExit(180000))
                    {
                        process.Kill();
                        process.WaitForExit();
                        throw new IOException("MakeTP nie zakończył pracy w ciągu 3 minut.");
                    }
                    process.WaitForExit();
                    if (process.ExitCode != 0)
                        throw new IOException("MakeTP zwrócił kod " + process.ExitCode + ".");
                }

                if (!File.Exists(candidate) || new FileInfo(candidate).Length == 0)
                    throw new IOException("MakeTP nie utworzył poprawnego pliku TP.");

                if (replace && File.Exists(target))
                    File.Replace(candidate, target, null);
                else
                    File.Move(candidate, target);
                log("Gotowe. Zapisano " + target);
            }
            finally
            {
                DeleteOwnedFile(candidate);
                DeleteOwnedFile(stagedLs);
                DeleteOwnedFile(stagedTp);
            }
        }
    }

    private void ArchiveLeftover(string path, string stage)
    {
        if (!File.Exists(path))
            return;
        string archive = Path.Combine(stage, "_maketp_recovery");
        Directory.CreateDirectory(archive);
        string destination = Path.Combine(archive, Guid.NewGuid().ToString("N") + "-" + Path.GetFileName(path));
        File.Move(path, destination);
        log("Odzyskano plik roboczy po poprzedniej próbie: " + destination);
    }

    private void DeleteOwnedFile(string path)
    {
        try
        {
            File.Delete(path);
        }
        catch (IOException error)
        {
            log("Nie udało się posprzątać " + path + ": " + error.Message);
        }
        catch (UnauthorizedAccessException error)
        {
            log("Nie udało się posprzątać " + path + ": " + error.Message);
        }
    }

    private static string Quote(string value)
    {
        return "\"" + value + "\"";
    }
}
