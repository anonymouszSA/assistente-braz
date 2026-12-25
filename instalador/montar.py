"""Monta o instalador único do Kon: python montar.py

Precisa do Ollama instalado neste PC, de onde copia o programa da IA. O modelo não vai junto: o Kon o baixa na primeira vez.
Copia só o que o aplicativo precisa; nada da pasta de dados. O resultado fica em instalador/pacote.
"""
import hashlib, os, re, shutil, struct, subprocess, sys, zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
APP, SAI = AQUI.parent, AQUI / "pacote"
MONTA = SAI / "montagem"
PY, SITE, OLLAMA = Path(sys.base_prefix), Path(sys.prefix) / "Lib/site-packages", Path(os.environ["LOCALAPPDATA"]) / "Programs/Ollama"
VERSAO = re.search(r'^VERSAO = "([\d.]+)"', (APP / "atualizar.py").read_text(encoding="utf-8"), re.M)[1]
EXE = SAI / "Instalar-Assistente-Braz.exe"  # sem espaços: o GitHub trocaria por pontos
C = subprocess.DEVNULL

shutil.rmtree(MONTA, ignore_errors=True)
shutil.copytree(APP, MONTA / "app", ignore=shutil.ignore_patterns("__pycache__", "testes.py", "*.bat", ".*", "requirements.txt", "instalador", "imagens", "README.md"))
shutil.copytree(PY, MONTA / "python", ignore=lambda d, n: [x for x in n if x in {"__pycache__", "Doc", "include", "libs", "Scripts", "test", "idlelib", "ensurepip", "turtledemo", "site-packages", "NEWS.txt", "pydoc_data", "demos", "tzdata"} or x.startswith("_test")])
shutil.copytree(SITE, MONTA / "python/Lib/site-packages", ignore=lambda d, n: [x for x in n if x in ("__pycache__", "SelfTest") or x.startswith("_avif") or Path(d) == SITE and re.match(r"(pip|setuptools|wheel|deno)([-_.]|$)", x)])

ia = MONTA / "ia"
(ia / "lib/ollama").mkdir(parents=True)
shutil.copy2(OLLAMA / "ollama.exe", ia)
for f in (OLLAMA / "lib/ollama").iterdir():
    if f.is_file(): shutil.copy2(f, ia / "lib/ollama")
shutil.copytree(OLLAMA / "lib/ollama/vulkan", ia / "lib/ollama/vulkan")
shutil.copytree(AQUI / "receitas", ia / "receitas")

lic = MONTA / "licencas"
lic.mkdir()
shutil.copy2(PY / "LICENSE.txt", lic / "Python.txt")
for f in (ia / "lib/ollama").glob("*LICENSE"): shutil.copy2(f, lic / (f.name + ".txt"))
for qual, nome in (("leve", "Qwen3"), ("completa", "Qwen3.5")):
    for f in (ia / "receitas" / qual / "blobs").iterdir():
        if b"Apache License" in f.read_bytes(): shutil.copy2(f, lic / f"{nome} (Apache 2.0).txt")
(lic / "LEIA.txt").write_text("O Assistente Kon inclui: Python (PSF), Ollama (MIT, github.com/ollama/ollama) e llama.cpp (MIT). Na primeira vez, baixa o modelo Qwen3 ou Qwen3.5 da Alibaba Cloud (Apache 2.0) do repositório oficial do Ollama.\nAs bibliotecas do Python trazem a própria licença em python\\Lib\\site-packages.\n", encoding="utf-8")

from PIL import Image, ImageDraw
k = 1024
im = Image.new("RGBA", (k, k)); d = ImageDraw.Draw(im)
d.rounded_rectangle((0, 0, k - 1, k - 1), 230, fill="#0b0b12"); d.rounded_rectangle((170, 270, 854, 770), 185, fill="#ffffff")
for x in (400, 624): d.rounded_rectangle((x - 45, 435, x + 45, 605), 45, fill="#0b0b10")
im.save(MONTA / "braz.ico", sizes=[(s, s) for s in (16, 24, 32, 48, 64, 128, 256)])
(MONTA / "LEIA-ME.txt").write_text("""ASSISTENTE KON

- Clique no robozinho no alto da tela ou aperte Ctrl+Alt+B, e fale ou escreva.
- Na primeira vez, o Kon baixa a inteligência certa para o seu PC (uns 2,6 GB). O resto já funciona enquanto isso.
- Para chamar por voz, ligue em Configurações > Voz: "Atender quando eu disser Kon".
  A voz é entendida no seu PC, com um pacote de uns 130 MB que o Edge baixa depois do primeiro clique no robozinho.
- As atualizações ficam em Configurações > Atualizações.

A inteligência é básica: pode errar e não sabe de notícias recentes. Suas conversas com ela ficam no seu computador.
Para remover: Configurações do Windows > Aplicativos > Assistente Kon.
""", encoding="utf-8-sig")

# Bibliotecas vão só compiladas (metade do tamanho e abertura mais rápida), sem gravar o caminho deste PC. O código do Kon vai aberto.
base = [sys.executable, "-B"]
comum = ["-m", "compileall", "-q", "-f", "-j", "4", "--invalidation-mode", "unchecked-hash", "-s", str(MONTA), "-p", "Braz"]
libs = MONTA / "python/Lib"
subprocess.run([*base, *comum, "-b", str(libs)], stdout=C)
subprocess.run([*base, "-OO", *comum, "-b", str(libs / "site-packages/openai"), str(libs / "site-packages/anthropic")], stdout=C)  # sem os textos de ajuda
subprocess.run([*base, *comum, str(MONTA / "app")], stdout=C, check=True)
for f in libs.rglob("*.py"):
    if f.with_suffix(".pyc").exists(): f.unlink()
for f in libs.rglob("*.pyi"): f.unlink()

# nada pessoal pode ir junto
suspeito = re.compile(rb"C:[\\/]+Users[\\/]+(?!Public|<)[\w.]+|[\\/]" + re.escape(Path.home().name.encode()) + rb"\b|" + re.escape(Path.home().name.encode()) + rb"\d|sk-ant-api|gsk_[A-Za-z0-9]{20}|AIza[\w-]{30}", re.I)
achou = [(f, m.group()[:60]) for f in MONTA.rglob("*") if f.is_file() and f.stat().st_size < 60e6 and (m := suspeito.search(f.read_bytes()))]
for f, m in achou: print("VER:", f.relative_to(MONTA), m)
if any(Path.home().name.lower().encode() in m.lower() or f.relative_to(MONTA).parts[0] == "app" or f.name in ("direct_url.json",) for f, _ in achou): sys.exit("parei: há dado pessoal no pacote")

programa, pacote, versao = SAI / "programa.exe", SAI / "pacote.zip", SAI / "versao.txt"
total = 0
with zipfile.ZipFile(pacote, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for f in sorted(MONTA.rglob("*")):
        if f.is_file():
            total += f.stat().st_size
            z.write(f, f.relative_to(MONTA).as_posix())
versao.write_text(VERSAO)
subprocess.run([r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe", "/nologo", "/target:winexe", "/platform:x64", "/codepage:65001", "/optimize", f"/out:{programa}",
                f"/win32icon:{MONTA / 'braz.ico'}", f"/win32manifest:{AQUI / 'instalador.manifest'}", f"/resource:{versao},versao.txt", "/r:System.Windows.Forms.dll,System.Drawing.dll,System.IO.Compression.dll,Microsoft.CSharp.dll,System.Core.dll",
                str(AQUI / "Instalador.cs")], check=True)
dados = pacote.read_bytes()
EXE.write_bytes(programa.read_bytes() + dados + struct.pack("<q", len(dados)) + hashlib.sha256(dados).digest() + b"BRAZPACK")
for f in (programa, pacote, versao): f.unlink()
print("versão", VERSAO, "| instalado", round(total / 1e6), "MB | instalador", round(EXE.stat().st_size / 1e6), "MB | sha256", hashlib.sha256(EXE.read_bytes()).hexdigest())
