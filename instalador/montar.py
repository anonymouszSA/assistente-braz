"""Monta o pacote para amigos: python montar.py (completo) ou python montar.py leve. Rode antes preparar_ia.py. Copia só o que o aplicativo precisa; nada da pasta de dados."""
import hashlib, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI / "pacote"
RAIZ.mkdir(exist_ok=True)
LEVE = "leve" in sys.argv
MONTA, SAI = (RAIZ / "montagem-leve", RAIZ / "Assistente Braz Leve - enviar") if LEVE else (RAIZ / "montagem", RAIZ / "Assistente Braz - enviar")
APP = AQUI.parent
PY, SITE = Path(sys.base_prefix), Path(sys.prefix) / "Lib/site-packages"
NOME = "BrazLeve" if LEVE else "BrazCompleto"  # sem espaços: o GitHub trocaria por pontos
EXE = f"Instalar-{NOME}.exe"
PARTE = 1900 * 1024 * 1024  # cabe em pendrive FAT32 e no limite dos sites de envio
fora = shutil.ignore_patterns("__pycache__", "*.pyc")

for d in ("app", "python", "licencas"):
    shutil.rmtree(MONTA / d, ignore_errors=True)
shutil.copytree(APP, MONTA / "app", ignore=shutil.ignore_patterns("__pycache__", "testes.py", "*.bat", ".*", "requirements.txt", "instalador", "imagens", "README.md"))
shutil.copytree(PY, MONTA / "python", ignore=lambda d, n: [x for x in n if x in {"__pycache__", "Doc", "include", "libs", "Scripts", "test", "idlelib", "ensurepip", "turtledemo", "site-packages", "NEWS.txt"} or x.startswith("_test")])
shutil.copytree(SITE, MONTA / "python/Lib/site-packages", ignore=lambda d, n: [x for x in n if x == "__pycache__" or Path(d) == SITE and re.match(r"(pip|setuptools|wheel)([-_.]|$)", x)])
shutil.copy2(Path(sys.prefix) / "Scripts/deno.exe", MONTA / "python/deno.exe")

lic = MONTA / "licencas"
lic.mkdir()
shutil.copy2(PY / "LICENSE.txt", lic / "Python.txt")
for f in (MONTA / "ia/lib/ollama").glob("*LICENSE"):
    shutil.copy2(f, lic / (f.name + ".txt"))
for f in (MONTA / "ia/modelos/blobs").iterdir():
    if f.stat().st_size < 50000 and b"Apache License" in f.read_bytes():
        shutil.copy2(f, lic / "Qwen3 (Apache 2.0).txt")
(lic / "LEIA.txt").write_text(f"O Assistente Braz inclui: Python (PSF), Ollama (MIT, github.com/ollama/ollama), llama.cpp (MIT) e o modelo Qwen3 {'4B' if LEVE else '8B'} da Alibaba Cloud (Apache 2.0), com espaço de conversa ajustado.\nAs bibliotecas do Python trazem a própria licença em python\\Lib\\site-packages.\n", encoding="utf-8")

from PIL import Image, ImageDraw
k = 1024
im = Image.new("RGBA", (k, k)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, k - 1, k - 1), 230, fill="#0b0b12"); d.rounded_rectangle((170, 270, 854, 770), 185, fill="#ffffff")
for x in (400, 624): d.rounded_rectangle((x - 45, 435, x + 45, 605), 45, fill="#0b0b10")
im.save(MONTA / "braz.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
leia = """ASSISTENTE BRAZ

Para instalar
1. Deixe todos os arquivos desta pasta juntos.
2. Abra o arquivo que começa com "Instalar".
3. O Windows pode avisar que não conhece o programa, porque ele não tem assinatura paga.
   Só continue se recebeu os arquivos de alguém em quem confia: clique em Mais informações e em Executar assim mesmo.
4. Clique em Instalar e depois em Abrir o Braz.

Para usar
- Clique no robozinho no alto da tela ou aperte Ctrl+Alt+B, e fale ou escreva.
- Para chamar por voz, ligue em Configurações > Voz: "Atender quando eu disser E aí, Braz".
  Com isso ligado, o som do microfone vai continuamente para o serviço de voz da Microsoft.

O que o computador precisa
- Windows 10 ou 11 de 64 bits, com o Microsoft Edge, 16 GB de memória e uns 7 GB livres.
- Com placa de vídeo de 8 GB ou mais ele responde rápido. Sem ela funciona, mas bem devagar.

A inteligência é básica: pode errar e não sabe de notícias recentes. Suas conversas com ela ficam no seu computador.
Para remover: Configurações do Windows > Aplicativos > Assistente Braz.
"""
if LEVE:
    for a, b in (("ASSISTENTE BRAZ\n", "ASSISTENTE BRAZ, VERSÃO LEVE\n"), ("16 GB de memória e uns 7 GB livres", "8 GB de memória e uns 4 GB livres"),
                 ("Com placa de vídeo de 8 GB ou mais ele responde rápido. Sem ela funciona, mas bem devagar.", "Com placa de vídeo de 4 GB ou mais ele responde mais rápido. Sem ela, espere de 10 a 20 segundos por resposta, ou mais em PCs antigos.")):
        assert a in leia
        leia = leia.replace(a, b)
(MONTA / "LEIA-ME.txt").write_text(leia, encoding="utf-8-sig")

# deixa o Python já preparado: sem isto a primeira abertura leva mais de meio minuto (e sem gravar o caminho deste PC)
subprocess.run([sys.executable, "-B", "-m", "compileall", "-q", "-f", "-j", "4", "--invalidation-mode", "unchecked-hash", "-s", str(MONTA), "-p", "Braz", str(MONTA / "python/Lib"), str(MONTA / "app")], stdout=subprocess.DEVNULL)

# nada pessoal pode ir junto
suspeito = re.compile(rb"C:[\\/]+Users[\\/]+(?!Public|<)[\w.]+|[\\/]" + re.escape(Path.home().name.encode()) + rb"\b|" + re.escape(Path.home().name.encode()) + rb"\d|sk-ant-api|gsk_[A-Za-z0-9]{20}|AIza[\w-]{30}", re.I)
achou = [(f, m.group()[:60]) for f in MONTA.rglob("*") if f.is_file() and f.stat().st_size < 60e6 and "ia" != f.relative_to(MONTA).parts[0] and (m := suspeito.search(f.read_bytes()))]
for f, m in achou: print("VER:", f.relative_to(MONTA), m)
if any(Path.home().name.lower().encode() in m.lower() or f.relative_to(MONTA).parts[0] == "app" or f.name in ("direct_url.json",) for f, _ in achou): sys.exit("parei: há dado pessoal no pacote")


class Fatias:
    def __init__(self): self.n, self.pos, self.f, self.sha, self.lista, self.dentro = 0, 0, None, None, [], 0
    def write(self, b):
        b = memoryview(b).cast("B"); total = len(b)
        while len(b):
            if self.f is None:
                self.n += 1; self.nome = f"{NOME}.parte{self.n}"; self.f = open(SAI / self.nome, "wb"); self.sha = hashlib.sha256(); self.dentro = 0
            p = b[:PARTE - self.dentro]; self.f.write(p); self.sha.update(p); self.dentro += len(p); b = b[len(p):]
            if self.dentro == PARTE: self.fecha()
        self.pos += total; return total
    def fecha(self):
        if self.f: self.f.close(); self.lista.append((self.nome, self.dentro, self.sha.hexdigest())); self.f = None
    def flush(self): pass


SAI.mkdir(exist_ok=True)
for v in SAI.glob("*.parte*"): v.unlink()
s = Fatias(); total = 0
with zipfile.ZipFile(s, "w", zipfile.ZIP_DEFLATED, allowZip64=True, compresslevel=3) as z:
    for f in sorted(MONTA.rglob("*")):
        if f.is_file():
            n = f.stat().st_size; total += n
            z.write(f, f.relative_to(MONTA).as_posix(), zipfile.ZIP_STORED if n > 1e9 else None)
s.fecha()
lista = RAIZ / "lista.txt"
lista.write_text(f"total|{total}\n" + "".join(f"{a}|{b}|{c}\n" for a, b, c in s.lista), encoding="utf-8")
subprocess.run([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe", "/nologo", "/target:winexe", "/platform:x64", "/codepage:65001", "/optimize", f"/out:{SAI / EXE}",
                f"/win32icon:{MONTA / 'braz.ico'}", f"/win32manifest:{AQUI / 'instalador.manifest'}", f"/resource:{lista},lista.txt", "/r:System.Windows.Forms.dll,System.Drawing.dll,System.IO.Compression.dll,Microsoft.CSharp.dll,System.Core.dll",
                str(AQUI / "Instalador.cs")], check=True)
shutil.copy2(MONTA / "LEIA-ME.txt", SAI)
print("instalado MB", round(total / 1e6)); [print(f.name, round(f.stat().st_size / 1e6), "MB") for f in sorted(SAI.iterdir())]
