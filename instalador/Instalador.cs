// Instalador do Assistente Kon. Instala na conta da pessoa, sem senha de administrador.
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

[assembly: AssemblyTitle("Instalador do Assistente Kon")]
[assembly: AssemblyProduct("Assistente Kon")]
[assembly: AssemblyVersion("1.4.0.0")]

/// O pacote vai no fim do próprio instalador: [programa][zip][tamanho do zip][SHA-256 do zip]["BRAZPACK"].
class Pacote : Stream {
    const int Rodape = 48; readonly FileStream f; public readonly long Inicio, Total; public readonly string Soma; long pos;
    Pacote(FileStream arq, long inicio, long total, string soma) { f = arq; Inicio = inicio; Total = total; Soma = soma; }
    public static Pacote Abrir(string exe) {
        var f = new FileStream(exe, FileMode.Open, FileAccess.Read, FileShare.Read, 1 << 20); var b = new byte[Rodape];
        if (f.Length > Rodape) { f.Position = f.Length - Rodape; int n = 0, l; while (n < Rodape && (l = f.Read(b, n, Rodape - n)) > 0) n += l; }
        long t = BitConverter.ToInt64(b, 0);
        if (System.Text.Encoding.ASCII.GetString(b, 40, 8) != "BRAZPACK" || t <= 0 || t > f.Length - Rodape) { f.Dispose(); return null; }
        return new Pacote(f, f.Length - Rodape - t, t, BitConverter.ToString(b, 8, 32));
    }
    public override int Read(byte[] b, int o, int n) { if (pos >= Total) return 0; if (f.Position != Inicio + pos) f.Position = Inicio + pos; int l = f.Read(b, o, (int)Math.Min(n, Total - pos)); pos += l; return l; }
    public override long Seek(long d, SeekOrigin de) { pos = de == SeekOrigin.Begin ? d : de == SeekOrigin.Current ? pos + d : Total + d; return pos; }
    public override bool CanRead { get { return true; } } public override bool CanSeek { get { return true; } } public override bool CanWrite { get { return false; } }
    public override long Length { get { return Total; } } public override long Position { get { return pos; } set { pos = value; } }
    public override void Flush() { } public override void SetLength(long v) { throw new NotSupportedException(); } public override void Write(byte[] b, int o, int n) { throw new NotSupportedException(); }
    protected override void Dispose(bool d) { f.Dispose(); base.Dispose(d); }
}

static class Trabalho {
    public const string Marca = "braz.instalado", Chave = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\AssistenteBraz";
    public static string Padrao { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\Assistente Braz"); } }
    static string Menu { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs), "Assistente Kon.lnk"); } }
    static string Mesa { get { return Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory), "Assistente Kon.lnk"); } }

    /// Até a 1.3.1 o aplicativo se chamava Assistente Braz. A pasta de instalação continua com esse nome, para a atualização funcionar.
    static string MenuAntigo { get { return Path.Combine(Path.GetDirectoryName(Menu) ?? "", "Assistente Braz.lnk"); } }
    static string MesaAntiga { get { return Path.Combine(Path.GetDirectoryName(Mesa) ?? "", "Assistente Braz.lnk"); } }
    static bool TirarAtalho(string lnk, string destino) {
        if (!Path.IsPathRooted(lnk) || !File.Exists(lnk) || !AlvoDoAtalho(lnk).StartsWith(destino + "\\", StringComparison.OrdinalIgnoreCase)) return false;
        File.Delete(lnk); return true;
    }

    static string Versao { get { using (var r = new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream("versao.txt"))) return r.ReadToEnd().Trim(); } }
    /// O que cada versão troca. A inteligência baixada (ia\modelos) nunca entra aqui.
    static readonly string[] Trocar = { "app", "python", "licencas", @"ia\lib", @"ia\receitas", @"ia\ollama.exe", "braz.ico", "LEIA-ME.txt" };
    static bool Existe(string c) { return File.Exists(c) || Directory.Exists(c); }
    static void Mover(string de, string para) {
        Directory.CreateDirectory(Path.GetDirectoryName(para));
        for (int vez = 0; ; vez++) try { if (Directory.Exists(de)) Directory.Move(de, para); else File.Move(de, para); return; } catch (Exception x) { if (vez >= 20 || !(x is IOException || x is UnauthorizedAccessException)) throw; Thread.Sleep(500); }
    }
    static void Limpar(string pasta) { for (int vez = 0; vez < 10 && Directory.Exists(pasta); vez++) try { Directory.Delete(pasta, true); } catch (Exception x) { if (!(x is IOException || x is UnauthorizedAccessException)) throw; Thread.Sleep(500); } }

    public static void Instalar(string destino, bool mesa, bool atualizar, Action<int, string> diz) {
        destino = Path.GetFullPath(destino).TrimEnd('\\');
        bool jaTinha = File.Exists(Path.Combine(destino, Marca));
        if (Directory.Exists(destino) && !jaTinha && Directory.EnumerateFileSystemEntries(destino).Any()) throw new Exception("A pasta de instalação já existe e tem outros arquivos: " + destino);
        string novo = Path.Combine(destino, ".novo"), velho = Path.Combine(destino, ".velho"); var b = new byte[1 << 20]; long feito = 0, tudo;
        using (var pac = Pacote.Abrir(Application.ExecutablePath)) {
            if (pac == null) throw new Exception("O instalador veio incompleto. Baixe de novo.");
            using (var sha = SHA256.Create()) {
                int n; while ((n = pac.Read(b, 0, b.Length)) > 0) { sha.TransformBlock(b, 0, n, null, 0); feito += n; diz((int)(feito * 20 / pac.Total), "Conferindo o instalador…"); }
                sha.TransformFinalBlock(b, 0, 0);
                if (BitConverter.ToString(sha.Hash) != pac.Soma) throw new Exception("O instalador veio danificado. Baixe de novo.");
            }
            pac.Position = 0;
            using (var z = new ZipArchive(pac, ZipArchiveMode.Read)) {
                tudo = z.Entries.Sum(e => e.Length);
                long livre = new DriveInfo(Path.GetPathRoot(destino)).AvailableFreeSpace, precisa = tudo + (jaTinha ? 500L << 20 : 4L << 30);
                if (livre < precisa) throw new Exception("Falta espaço no disco. São necessários " + (precisa / (1 << 30) + 1) + " GB livres.");
                try {
                    Limpar(novo); Directory.CreateDirectory(novo); File.WriteAllText(Path.Combine(destino, Marca), Versao); feito = 0;
                    foreach (var e in z.Entries) {
                        string alvo = Path.GetFullPath(Path.Combine(novo, e.FullName));
                        if (!alvo.StartsWith(novo + "\\", StringComparison.OrdinalIgnoreCase)) throw new Exception("Pacote inválido.");
                        if (e.FullName.EndsWith("/")) { Directory.CreateDirectory(alvo); continue; }
                        Directory.CreateDirectory(Path.GetDirectoryName(alvo));
                        using (var de = e.Open()) using (var para = new FileStream(alvo, FileMode.Create, FileAccess.Write, FileShare.None, 1 << 16)) {
                            int n; while ((n = de.Read(b, 0, b.Length)) > 0) { para.Write(b, 0, n); feito += n; diz(20 + (int)(feito * 70 / tudo), "Copiando o Kon…"); }
                        }
                    }
                } catch { if (jaTinha) Limpar(novo); else try { Apagar(destino); } catch { } throw; }
            }
        }
        // só agora mexe na versão que está em uso; se algo falhar, ela volta inteira
        diz(92, "Trocando a versão…");
        if (atualizar) for (int i = 0; i < 20 && Rodando(destino); i++) Thread.Sleep(500);
        Fechar(destino); Limpar(velho); var trocados = new List<string>();
        try {
            foreach (var t in Trocar) { string c = Path.Combine(destino, t); if (Existe(c)) { Mover(c, Path.Combine(velho, t)); trocados.Add(t); } }
            foreach (var t in Trocar) { string c = Path.Combine(novo, t); if (Existe(c)) Mover(c, Path.Combine(destino, t)); }
        } catch {
            foreach (var t in trocados) { string c = Path.Combine(destino, t); if (Directory.Exists(c)) Limpar(c); else if (File.Exists(c)) File.Delete(c); Mover(Path.Combine(velho, t), c); }
            if (jaTinha) Limpar(novo); else try { Apagar(destino); } catch { }
            throw;
        }
        Limpar(novo); Limpar(velho);
        SoOPrograma(Path.Combine(destino, "Desinstalar.exe"));
        TirarAtalho(MenuAntigo, destino); if (TirarAtalho(MesaAntiga, destino)) mesa = true; // troca o atalho de nome
        Atalho(Menu, destino); if (mesa) Atalho(Mesa, destino);
        using (var k = Registry.CurrentUser.CreateSubKey(Chave)) {
            k.SetValue("DisplayName", "Assistente Kon"); k.SetValue("DisplayVersion", Versao); k.SetValue("Publisher", "Assistente Kon");
            k.SetValue("DisplayIcon", Path.Combine(destino, "braz.ico")); k.SetValue("InstallLocation", destino);
            k.SetValue("UninstallString", "\"" + Path.Combine(destino, "Desinstalar.exe") + "\" /desinstalar");
            k.SetValue("EstimatedSize", (int)(tudo / 1024), RegistryValueKind.DWord); k.SetValue("NoModify", 1); k.SetValue("NoRepair", 1);
        }
        diz(100, "Pronto!");
    }

    /// O desinstalador é este mesmo programa, sem o pacote no fim.
    static void SoOPrograma(string alvo) {
        long n; using (var p = Pacote.Abrir(Application.ExecutablePath)) n = p.Inicio;
        using (var de = new FileStream(Application.ExecutablePath, FileMode.Open, FileAccess.Read, FileShare.Read)) using (var para = new FileStream(alvo, FileMode.Create)) {
            var b = new byte[n]; int o = 0, l; while (o < n && (l = de.Read(b, o, (int)n - o)) > 0) o += l; para.Write(b, 0, o);
        }
    }

    static void Atalho(string lnk, string destino) {
        if (!Path.IsPathRooted(lnk)) return; // o Windows não informou a pasta
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); dynamic s = shell.CreateShortcut(lnk);
        s.TargetPath = Path.Combine(destino, @"python\pythonw.exe"); s.Arguments = "-E -s \"" + Path.Combine(destino, @"app\braz.py") + "\"";
        s.WorkingDirectory = destino; s.IconLocation = Path.Combine(destino, "braz.ico"); s.Description = "Assistente Kon"; s.Save();
    }
    static string AlvoDoAtalho(string lnk) { dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell")); return (string)shell.CreateShortcut(lnk).TargetPath; }

    public static void Abrir(string destino) {
        Process.Start(new ProcessStartInfo(Path.Combine(destino, @"python\pythonw.exe"), "-E -s \"" + Path.Combine(destino, @"app\braz.py") + "\"") { WorkingDirectory = destino, UseShellExecute = false });
    }

    static IEnumerable<Process> Dele(string destino) {
        foreach (var p in Process.GetProcesses()) {
            bool e = false; try { e = p.Id != Process.GetCurrentProcess().Id && p.MainModule.FileName.StartsWith(destino + "\\", StringComparison.OrdinalIgnoreCase); } catch (System.ComponentModel.Win32Exception) { } catch (InvalidOperationException) { }
            if (e) yield return p;
        }
    }
    static bool Rodando(string destino) { return Dele(destino).Any(); }

    /// Fecha só o que está rodando de dentro da pasta do Kon.
    static void Fechar(string destino) {
        for (int vez = 0; vez < 3; vez++) {
            bool havia = false;
            foreach (var p in Dele(destino)) try { havia = true; p.Kill(); p.WaitForExit(5000); } catch (System.ComponentModel.Win32Exception) { } catch (InvalidOperationException) { }
            if (!havia) return; Thread.Sleep(500);
        }
    }

    static void Apagar(string destino) {
        if (!File.Exists(Path.Combine(destino, Marca))) throw new Exception("Esta pasta não é do Assistente Kon: " + destino);
        // só o que o instalador pôs; o que a pessoa tiver colocado na pasta fica
        foreach (var d in new[] { "app", "python", "ia", "licencas", ".novo", ".velho" }) { var c = Path.Combine(destino, d); if (Directory.Exists(c)) Directory.Delete(c, true); }
        foreach (var f in new[] { "braz.ico", "LEIA-ME.txt", "Desinstalar.exe", Marca }) File.Delete(Path.Combine(destino, f));
        if (!Directory.EnumerateFileSystemEntries(destino).Any()) Directory.Delete(destino);
    }

    public static void Desinstalar(string destino, bool dados) {
        if (!File.Exists(Path.Combine(destino, Marca))) throw new Exception("Não encontrei o Assistente Kon em " + destino);
        Fechar(destino);
        foreach (var l in new[] { Menu, Mesa, MenuAntigo, MesaAntiga }) TirarAtalho(l, destino);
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
        Text = "Assistente Kon"; ClientSize = new Size(500, 290); BackColor = Color.FromArgb(7, 7, 11); ForeColor = Color.White; Font = new Font("Segoe UI", 10.5f);
        FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath);
        Controls.Add(new Label { Text = tirar ? "Remover o Assistente Kon" : "Instalar o Assistente Kon", Font = new Font("Segoe UI Semibold", 18f), AutoSize = true, Location = new Point(26, 24) });
        texto = new Label { Text = tirar ? "O aplicativo e a inteligência dele serão apagados deste computador." : "Não precisa de conta nem de chave. Ao abrir pela primeira vez, o Kon baixa sozinho a inteligência certa para este PC, de 2,5 ou 5,2 GB.", Location = new Point(30, 76), Size = new Size(440, 72), ForeColor = Color.FromArgb(190, 190, 200) };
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
            try { if (tirar) Trabalho.Desinstalar(destino, marcado); else Trabalho.Instalar(destino, marcado, false, (p, t) => { if (p == ultimo) return; ultimo = p; BeginInvoke((Action)(() => { barra.Value = p; texto.Text = t; })); }); }
            catch (Exception x) { erro = x.Message; }
            BeginInvoke((Action)(() => {
                andando = false; ok.Enabled = true; barra.Visible = false;
                if (erro != null) { texto.Text = erro; ok.Text = "Tentar de novo"; caixa.Enabled = true; return; }
                pronto = true; caixa.Visible = false; ok.Text = tirar ? "Fechar" : "Abrir o Kon";
                texto.Text = tirar ? "O Assistente Kon foi removido." : "Tudo pronto! O Kon aparece no alto da tela e começa a baixar a inteligência dele. Você já pode usar o resto enquanto isso.";
            }));
        }) { IsBackground = true }.Start();
    }
}

static class Programa {
    [STAThread] static int Main(string[] a) {
        Application.EnableVisualStyles();
        bool tirar = a.Contains("/desinstalar") || Path.GetFileName(Application.ExecutablePath).Equals("Desinstalar.exe", StringComparison.OrdinalIgnoreCase), atualizar = a.Contains("/atualizar"), calado = a.Contains("/silencioso");
        string pasta = a.Where(x => x.StartsWith("/pasta=")).Select(x => x.Substring(7)).FirstOrDefault() ?? (tirar ? Path.GetDirectoryName(Application.ExecutablePath) : Trabalho.Padrao);
        if (tirar && !a.Contains("/copia")) { // roda de uma cópia, para poder apagar a própria pasta
            string c = Path.Combine(Path.GetTempPath(), "Remover Assistente Kon " + Guid.NewGuid().ToString("N").Substring(0, 8) + ".exe"); File.Copy(Application.ExecutablePath, c, true);
            var p = Process.Start(new ProcessStartInfo(c, "/desinstalar /copia " + (calado ? "/silencioso " : "") + "\"/pasta=" + pasta + "\"") { UseShellExecute = false }); return 0;
        }
        if (calado) {
            string log = a.Where(x => x.StartsWith("/registro=")).Select(x => x.Substring(10)).FirstOrDefault();
            try { if (tirar) Trabalho.Desinstalar(pasta, false); else Trabalho.Instalar(pasta, !atualizar && !a.Contains("/semdesktop"), atualizar, (p, t) => { }); if (atualizar) Trabalho.Abrir(pasta); if (log != null) File.WriteAllText(log, "ok"); return 0; }
            catch (Exception x) { if (log != null) File.WriteAllText(log, x.Message); if (atualizar) try { Trabalho.Abrir(pasta); } catch { } return 1; }
        }
        Application.Run(new Janela(tirar, pasta)); return 0;
    }
}
