// Instalador do Assistente Braz. Instala na conta da pessoa, sem senha de administrador.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Instalador do Assistente Braz")]
[assembly: AssemblyProduct("Assistente Braz")]
[assembly: AssemblyVersion("1.0.0.0")]

class Parte { public string Nome; public long Tamanho; public string Soma; }

/// Lê as partes do pacote como se fossem um arquivo só.
class Juntas : Stream {
    readonly List<FileStream> arqs; readonly long[] inicio; readonly long total; long pos;
    public Juntas(IEnumerable<string> nomes) {
        arqs = nomes.Select(n => new FileStream(n, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20)).ToList();
        inicio = new long[arqs.Count];
        for (int i = 0; i < arqs.Count; i++) { inicio[i] = total; total += arqs[i].Length; }
    }
    public override int Read(byte[] b, int o, int n) {
        if (pos >= total) return 0;
        int i = arqs.Count - 1; while (inicio[i] > pos) i--;
        long dentro = pos - inicio[i];
        if (arqs[i].Position != dentro) arqs[i].Position = dentro;
        int lidos = arqs[i].Read(b, o, (int)Math.Min(n, arqs[i].Length - dentro)); pos += lidos; return lidos;
    }
    public override long Seek(long d, SeekOrigin de) { pos = de == SeekOrigin.Begin ? d : de == SeekOrigin.Current ? pos + d : total + d; return pos; }
    public override bool CanRead { get { return true; } } public override bool CanSeek { get { return true; } } public override bool CanWrite { get { return false; } }
    public override long Length { get { return total; } } public override long Position { get { return pos; } set { pos = value; } }
    public override void Flush() { } public override void SetLength(long v) { throw new NotSupportedException(); } public override void Write(byte[] b, int o, int n) { throw new NotSupportedException(); }
    protected override void Dispose(bool d) { foreach (var a in arqs) a.Dispose(); base.Dispose(d); }
}

static class Trabalho {
    public const string Marca = "braz.instalado", Chave = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\AssistenteBraz";
    public static string Padrao { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Assistente Braz"); } }
    static string Menu { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Assistente Braz.lnk"); } }
    static string Mesa { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Assistente Braz.lnk"); } }

    public static int Tamanho { get { return (int)Math.Ceiling(long.Parse(Recurso("lista.txt").Split('|', '\r', '\n')[1]) / 1e9); } }
    static string Recurso(string nome) { using (var r = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(nome))) return r.ReadToEnd(); }

    public static void Instalar(string destino, bool mesa, Action<int, string> diz) {
        string aqui = Path.GetDirectoryName(Application.ExecutablePath);
        var linhas = Recurso("lista.txt").Split(new[] { '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries).Select(l => l.Split('|')).ToList();
        long precisa = long.Parse(linhas[0][1]);
        var partes = linhas.Skip(1).Select(c => new Parte { Nome = Path.Combine(aqui, c[0]), Tamanho = long.Parse(c[1]), Soma = c[2] }).ToList();
        foreach (var p in partes) {
            if (!File.Exists(p.Nome)) throw new Exception("Falta o arquivo “" + Path.GetFileName(p.Nome) + "”. Deixe todos os arquivos do Braz na mesma pasta e abra de novo.");
            if (new FileInfo(p.Nome).Length != p.Tamanho) throw new Exception("O arquivo “" + Path.GetFileName(p.Nome) + "” veio incompleto. Baixe de novo só esse arquivo.");
        }
        destino = Path.GetFullPath(destino).TrimEnd('\\');
        bool jaTinha = File.Exists(Path.Combine(destino, Marca));
        if (Directory.Exists(destino) && !jaTinha && Directory.EnumerateFileSystemEntries(destino).Any()) throw new Exception("A pasta de instalação já existe e tem outros arquivos: " + destino);
        long livre = new DriveInfo(Path.GetPathRoot(destino)).AvailableFreeSpace;
        if (livre < precisa + (1L << 30)) throw new Exception("Falta espaço no disco. São necessários " + (precisa / (1 << 30) + 2) + " GB livres.");

        long total = partes.Sum(p => p.Tamanho), feito = 0; var b = new byte[1 << 20];
        foreach (var p in partes)
            using (var sha = SHA256.Create()) using (var f = new FileStream(p.Nome, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20)) {
                int n; while ((n = f.Read(b, 0, b.Length)) > 0) { sha.TransformBlock(b, 0, n, null, 0); feito += n; diz((int)(feito * 35 / total), "Conferindo os arquivos…"); }
                sha.TransformFinalBlock(b, 0, 0);
                if (BitConverter.ToString(sha.Hash).Replace("-", "").ToLower() != p.Soma) throw new Exception("O arquivo “" + Path.GetFileName(p.Nome) + "” está danificado. Baixe de novo só esse arquivo.");
            }

        Fechar(destino);
        Directory.CreateDirectory(destino);
        File.WriteAllText(Path.Combine(destino, Marca), "1.0");
        try {
            using (var j = new Juntas(partes.Select(p => p.Nome))) using (var z = new ZipArchive(j, ZipArchiveMode.Read)) {
                long tudo = z.Entries.Sum(e => e.Length); feito = 0;
                foreach (var e in z.Entries) {
                    string alvo = Path.GetFullPath(Path.Combine(destino, e.FullName));
                    if (!alvo.StartsWith(destino + "\\", StringComparison.OrdinalIgnoreCase)) throw new Exception("Pacote inválido.");
                    if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(alvo); continue; }
                    Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                    string texto = e.Length > (1 << 30) ? "Copiando a inteligência do Braz…" : "Copiando o Braz…";
                    using (var de = e.Open()) using (var para = new FileStream(alvo, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 20)) {
                        int n; while ((n = de.Read(b, 0, b.Length)) > 0) { para.Write(b, 0, n); feito += n; diz(35 + (int)(feito * 63 / tudo), texto); }
                    }
                }
            }
            File.Copy(Application.ExecutablePath, Path.Combine(destino, "Desinstalar.exe"), true);
            Atalho(Menu, destino); if (mesa) Atalho(Mesa, destino);
            using (var k = Registry.CurrentUser.CreateSubKey(Chave)) {
                k.SetValue("DisplayName", "Assistente Braz"); k.SetValue("DisplayVersion", "1.0"); k.SetValue("Publisher", "Assistente Braz");
                k.SetValue("DisplayIcon", Path.Combine(destino, "braz.ico")); k.SetValue("InstallLocation", destino);
                k.SetValue("UninstallString", "\"" + Path.Combine(destino, "Desinstalar.exe") + "\" /desinstalar");
                k.SetValue("EstimatedSize", (int)(precisa / 1024), RegistryValueKind.DWord); k.SetValue("NoModify", 1); k.SetValue("NoRepair", 1);
            }
        } catch { if (!jaTinha) try { Apagar(destino); } catch { } throw; }
        diz(100, "Pronto!");
    }

    static void Atalho(string lnk, string destino) {
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); dynamic s = shell.CreateShortcut(lnk);
        s.TargetPath = Path.Combine(destino, @"python\pythonw.exe"); s.Arguments = "-E -s \"" + Path.Combine(destino, @"app\braz.py") + "\"";
        s.WorkingDirectory = destino; s.IconLocation = Path.Combine(destino, "braz.ico"); s.Description = "Assistente Braz"; s.Save();
    }
    static string AlvoDoAtalho(string lnk) { dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); return (string)shell.CreateShortcut(lnk).TargetPath; }

    public static void Abrir(string destino) {
        Process.Start(new ProcessStartInfo(Path.Combine(destino, @"python\pythonw.exe"), "-E -s \"" + Path.Combine(destino, @"app\braz.py") + "\"") { WorkingDirectory = destino, UseShellExecute = false });
    }

    /// Fecha só o que está rodando de dentro da pasta do Braz.
    static void Fechar(string destino) {
        for (int vez = 0; vez < 3; vez++) {
            bool havia = false;
            foreach (var p in Process.GetProcesses()) try {
                if (p.Id != Process.GetCurrentProcess().Id && p.MainModule.FileName.StartsWith(destino + "\\", StringComparison.OrdinalIgnoreCase)) { havia = true; p.Kill(); p.WaitForExit(5000); }
            } catch (System.ComponentModel.Win32Exception) { } catch (InvalidOperationException) { }
            if (!havia) return; Thread.Sleep(500);
        }
    }

    static void Apagar(string destino) {
        if (!File.Exists(Path.Combine(destino, Marca))) throw new Exception("Esta pasta não é do Assistente Braz: " + destino);
        // só o que o instalador pôs; o que a pessoa tiver colocado na pasta fica
        foreach (var d in new[] { "app", "python", "ia", "licencas" }) { var c = Path.Combine(destino, d); if (Directory.Exists(c)) Directory.Delete(c, true); }
        foreach (var f in new[] { "braz.ico", "LEIA-ME.txt", "Desinstalar.exe", Marca }) File.Delete(Path.Combine(destino, f));
        if (!Directory.EnumerateFileSystemEntries(destino).Any()) Directory.Delete(destino);
    }

    public static void Desinstalar(string destino, bool dados) {
        if (!File.Exists(Path.Combine(destino, Marca))) throw new Exception("Não encontrei o Assistente Braz em " + destino);
        Fechar(destino);
        foreach (var l in new[] { Menu, Mesa }) if (File.Exists(l) && AlvoDoAtalho(l).StartsWith(destino + "\\", StringComparison.OrdinalIgnoreCase)) File.Delete(l);
        Apagar(destino);
        Registry.CurrentUser.DeleteSubKeyTree(Chave, false);
        var meus = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".assistente-braz");
        if (dados && Directory.Exists(meus)) Directory.Delete(meus, true);
    }
}

class Janela : Form {
    readonly Label texto; readonly ProgressBar barra; readonly Button ok; readonly CheckBox caixa; readonly bool tirar; readonly string destino; bool andando, pronto;
    public Janela(bool desinstalar, string pasta) {
        tirar = desinstalar; destino = pasta;
        AutoScaleMode = AutoScaleMode.Dpi; AutoScaleDimensions = new SizeF(96, 96);
        Text = "Assistente Braz"; ClientSize = new Size(500, 290); BackColor = Color.FromArgb(7, 7, 11); ForeColor = Color.White; Font = new Font("Segoe UI", 10.5f);
        FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Controls.Add(new Label { Text = tirar ? "Remover o Assistente Braz" : "Instalar o Assistente Braz", Font = new Font("Segoe UI Semibold", 18f), AutoSize = true, Location = new Point(26, 24) });
        texto = new Label { Text = tirar ? "O aplicativo e a inteligência dele serão apagados deste computador." : "Vem com a inteligência incluída: não precisa de conta, chave nem internet para pensar. Ocupa cerca de " + Trabalho.Tamanho + " GB.", Location = new Point(30, 76), Size = new Size(440, 72), ForeColor = Color.FromArgb(190, 190, 200) };
        caixa = new CheckBox { Text = tirar ? "Apagar também minhas conversas, tarefas e chaves" : "Criar um atalho na área de trabalho", Checked = !tirar, AutoSize = true, Location = new Point(31, 156) };
        barra = new ProgressBar { Location = new Point(30, 196), Size = new Size(440, 10), Visible = false };
        ok = new Button { Text = tirar ? "Remover" : "Instalar", Location = new Point(340, 226), Size = new Size(130, 40), FlatStyle = FlatStyle.Flat, BackColor = Color.FromArgb(255, 125, 71), ForeColor = Color.FromArgb(22, 8, 3), Font = new Font("Segoe UI Semibold", 11f) };
        ok.FlatAppearance.BorderSize = 0; ok.Click += Clique; AcceptButton = ok;
        Controls.AddRange(new Control[] { texto, caixa, barra, ok });
        FormClosing += (s, e) => { if (andando) e.Cancel = true; };
    }
    void Clique(object s, EventArgs e) {
        if (pronto) { if (!tirar) Trabalho.Abrir(destino); Close(); return; }
        andando = true; ok.Enabled = false; caixa.Enabled = false; barra.Visible = true; bool marcado = caixa.Checked; int ultimo = -1;
        if (tirar) barra.Style = ProgressBarStyle.Marquee;
        new Thread(() => {
            string erro = null;
            try { if (tirar) Trabalho.Desinstalar(destino, marcado); else Trabalho.Instalar(destino, marcado, (p, t) => { if (p == ultimo) return; ultimo = p; BeginInvoke((Action)(() => { barra.Value = p; texto.Text = t; })); }); }
            catch (Exception x) { erro = x.Message; }
            BeginInvoke((Action)(() => {
                andando = false; ok.Enabled = true; barra.Visible = false;
                if (erro != null) { texto.Text = erro; ok.Text = "Tentar de novo"; caixa.Enabled = true; return; }
                pronto = true; caixa.Visible = false; ok.Text = tirar ? "Fechar" : "Abrir o Braz";
                texto.Text = tirar ? "O Assistente Braz foi removido." : "Tudo pronto! Na primeira vez, o Braz e a inteligência dele podem levar até um minuto para acordar. Depois fica rápido. Ele aparece no alto da tela.";
            }));
        }) { IsBackground = true }.Start();
    }
}

static class Programa {
    [STAThread] static int Main(string[] a) {
        Application.EnableVisualStyles();
        bool tirar = a.Contains("/desinstalar"), calado = a.Contains("/silencioso");
        string pasta = a.Where(x => x.StartsWith("/pasta=")).Select(x => x.Substring(7)).FirstOrDefault() ?? (tirar ? Path.GetDirectoryName(Application.ExecutablePath) : Trabalho.Padrao);
        if (tirar && !a.Contains("/copia")) { // roda de uma cópia, para poder apagar a própria pasta
            string c = Path.Combine(Path.GetTempPath(), "Remover Assistente Braz " + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe"); File.Copy(Application.ExecutablePath, c, true);
            var p = Process.Start(new ProcessStartInfo(c, "/desinstalar /copia " + (calado ? "/silencioso " : "") + "\"/pasta=" + pasta + "\"") { UseShellExecute = false }); return 0;
        }
        if (calado) {
            string log = a.Where(x => x.StartsWith("/registro=")).Select(x => x.Substring(10)).FirstOrDefault();
            try { if (tirar) Trabalho.Desinstalar(pasta, false); else Trabalho.Instalar(pasta, !a.Contains("/semdesktop"), (p, t) => { }); if (log != null) File.WriteAllText(log, "ok"); return 0; }
            catch (Exception x) { if (log != null) File.WriteAllText(log, x.Message); return 1; }
        }
        Application.Run(new Janela(tirar, pasta)); return 0;
    }
}
