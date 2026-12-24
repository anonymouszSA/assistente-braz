"""Verificação do PC. Só olha e mede; nada é apagado ou alterado."""
import ctypes
import os
import shutil
import tempfile
import threading
import time
import winreg
from ctypes import wintypes
from pathlib import Path

import psutil

PASSOS = [("🧠", "Olhando a memória"), ("🔥", "Vendo quem usa o processador"), ("🚀", "Programas que abrem com o PC"),
          ("🗑️", "Procurando arquivos temporários"), ("💿", "Medindo o disco"), ("♻️", "Conferindo a lixeira")]
ABRIR = {"tarefas": "taskmgr.exe", "inicializacao": "ms-settings:startupapps", "armazenamento": "ms-settings:storagesense",
         "lixeira": "shell:RecycleBinFolder", "gravar": "ms-screenclip:?type=recording"}
OCULTOS = {"system idle process", "system", "registry", "memory compression", "idle", ""}

_trava = threading.Lock()
estado = {"rodando": False, "passo": 0, "porcento": 0, "detalhe": "", "achados": [], "resumo": ""}


def tamanho(b):
    for un in ("bytes", "KB", "MB", "GB"):
        if b < 1024 or un == "GB":
            return f"{b:.1f} {un}".replace(".", ",") if un == "GB" and b < 100 else f"{b:.0f} {un}"
        b /= 1024


def _mudar(**campos):
    with _trava:
        estado.update(campos)


def ler_estado():
    with _trava:
        return {**estado, "achados": list(estado["achados"]), "passos": PASSOS}


def _nome(p):
    return p.rsplit(".", 1)[0] if p.lower().endswith(".exe") else p


def por_programa(medida):
    """Soma uma medida por nome de programa, do maior para o menor."""
    soma = {}
    for p in psutil.process_iter(["name"]):
        nome = p.info["name"] or ""
        if nome.lower() in OCULTOS:
            continue
        try:
            soma[_nome(nome)] = soma.get(_nome(nome), 0) + medida(p)
        except psutil.Error:
            pass
        _mudar(detalhe=nome)
    return sorted(soma.items(), key=lambda i: -i[1])


def memoria():
    m = psutil.virtual_memory()
    maiores = por_programa(lambda p: p.memory_info().rss)[:3]
    quem = ", ".join(f"{n} ({tamanho(b)})" for n, b in maiores)
    return {"titulo": f"Memória {m.percent:.0f}% em uso", "detalhe": f"{tamanho(m.used)} de {tamanho(m.total)}. Quem mais usa: {quem}.",
            "atencao": m.percent >= 85, "abrir": "tarefas", "botao": "Ver programas"}


def processador():
    psutil.cpu_percent()
    lista = list(psutil.process_iter(["name"]))
    for p in lista:
        try:
            p.cpu_percent()
        except psutil.Error:
            pass
    time.sleep(1.5)
    total, soma = psutil.cpu_percent(), {}
    for p in lista:
        nome = p.info["name"] or ""
        try:
            uso = p.cpu_percent() / (psutil.cpu_count() or 1)
        except psutil.Error:
            continue
        if nome.lower() not in OCULTOS:
            soma[_nome(nome)] = soma.get(_nome(nome), 0) + uso
            _mudar(detalhe=nome)
    ativos = [f"{n} ({v:.0f}%)" for n, v in sorted(soma.items(), key=lambda i: -i[1])[:3] if v >= 1]
    return {"titulo": f"Processador {total:.0f}% em uso", "detalhe": f"Quem mais usa: {', '.join(ativos)}." if ativos else "Nenhum programa pesando agora.",
            "atencao": total >= 80, "abrir": "tarefas", "botao": "Ver programas"}


def programas_no_inicio():
    """Entradas de inicialização ainda ativas, como na lista do Windows."""
    nomes = []
    base = r"Software\Microsoft\Windows\CurrentVersion"

    def valores(raiz, caminho):
        try:
            with winreg.OpenKey(raiz, caminho) as k:
                return {winreg.EnumValue(k, i)[0]: winreg.EnumValue(k, i)[1] for i in range(winreg.QueryInfoKey(k)[1])}
        except OSError:
            return {}

    def ativo(aprovados, nome):
        v = aprovados.get(nome)
        return not (isinstance(v, bytes) and v and v[0] & 1)

    for raiz in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for chave, lista in ((r"\Run", "Run"), (r"\..\WOW6432Node", "Run32")):
            caminho = base + chave if lista == "Run" else r"Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"
            if lista == "Run32" and raiz == winreg.HKEY_CURRENT_USER:
                continue
            aprovados = valores(raiz, base + r"\Explorer\StartupApproved" + "\\" + lista)
            nomes += [n for n in valores(raiz, caminho) if n and ativo(aprovados, n)]
        pasta = Path(os.environ.get("APPDATA" if raiz == winreg.HKEY_CURRENT_USER else "PROGRAMDATA", "")) / r"Microsoft\Windows\Start Menu\Programs\Startup"
        aprovados = valores(raiz, base + r"\Explorer\StartupApproved\StartupFolder")
        if pasta.is_dir():
            nomes += [f.stem for f in pasta.iterdir() if f.name.lower() != "desktop.ini" and ativo(aprovados, f.name)]
    return sorted(set(nomes), key=str.lower)


def inicializacao():
    nomes = programas_no_inicio()
    for n in nomes:
        _mudar(detalhe=n)
        time.sleep(0.05)
    lista = ", ".join(nomes[:6]) + (f" e mais {len(nomes) - 6}" if len(nomes) > 6 else "")
    titulo = f"{len(nomes)} {'programa abre' if len(nomes) == 1 else 'programas abrem'} com o PC" if nomes else "Nenhum programa abre com o PC"
    return {"titulo": titulo, "detalhe": f"{lista}." if nomes else "A inicialização está limpa.", "atencao": len(nomes) >= 8,
            "abrir": "inicializacao", "botao": "Escolher quais abrem"}


def temporarios(limite=8):
    soma, fim, completo = 0, time.monotonic() + limite, True
    for raiz, _, arquivos in os.walk(tempfile.gettempdir()):
        for a in arquivos:
            try:
                soma += os.stat(os.path.join(raiz, a)).st_size
            except OSError:
                pass
            _mudar(detalhe=a)
        if time.monotonic() > fim:
            completo = False
            break
    return {"titulo": f"{'' if completo else 'Mais de '}{tamanho(soma)} em arquivos temporários", "detalhe": "O Windows pode limpar isso com segurança nas configurações de armazenamento.",
            "atencao": soma >= 2 * 1024 ** 3, "abrir": "armazenamento", "botao": "Abrir limpeza do Windows"}


def disco():
    unidade = os.environ.get("SystemDrive", "C:") + "\\"
    _mudar(detalhe=unidade)
    d = shutil.disk_usage(unidade)
    livre = d.free / d.total * 100
    return {"titulo": f"{tamanho(d.free)} livres no disco", "detalhe": f"{livre:.0f}% de {tamanho(d.total)} no disco {unidade[:2]}", "atencao": livre < 12,
            "abrir": "armazenamento", "botao": "Ver o que ocupa espaço"}


def lixeira():
    class Info(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("bytes", ctypes.c_longlong), ("itens", ctypes.c_longlong)]

    i = Info()
    i.cb = ctypes.sizeof(i)
    if ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(i)):
        i.itens = i.bytes = 0
    return {"titulo": f"{tamanho(i.bytes)} na Lixeira" if i.itens else "Lixeira vazia", "detalhe": f"{i.itens} {'item' if i.itens == 1 else 'itens'}." if i.itens else "Nada para esvaziar.",
            "atencao": i.bytes >= 1024 ** 3, "abrir": "lixeira", "botao": "Abrir a Lixeira"}


def _rodar(pausa):
    achados = []
    try:
        for n, passo in enumerate((memoria, processador, inicializacao, temporarios, disco, lixeira)):
            _mudar(passo=n, porcento=round(n / 6 * 100), detalhe="")
            comeco = time.monotonic()
            try:
                achados.append({"icone": PASSOS[n][0], **passo()})
            except Exception as e:
                achados.append({"icone": PASSOS[n][0], "titulo": PASSOS[n][1], "detalhe": f"Não consegui medir ({type(e).__name__}).", "atencao": False})
            time.sleep(max(0, pausa - (time.monotonic() - comeco)))  # dá tempo de acompanhar na tela
        alertas = [a["titulo"] for a in achados if a["atencao"]]
        if not alertas:
            resumo = "Terminei. Seu PC está bem, não achei nada pesando agora."
        else:
            resumo = f"Terminei. {'Um ponto merece' if len(alertas) == 1 else f'{len(alertas)} pontos merecem'} atenção: {'; '.join(alertas)}."
        _mudar(achados=achados, resumo=resumo, porcento=100, passo=6)
    finally:
        _mudar(rodando=False)


def verificar(pausa=0.9):
    with _trava:
        if estado["rodando"]:
            return
        estado.update(rodando=True, passo=0, porcento=0, detalhe="", achados=[], resumo="")
    threading.Thread(target=_rodar, args=(pausa,), daemon=True).start()


_uso = 0


def medir_sempre():
    """O psutil compara com a medida anterior da mesma thread, por isso uma só thread mede."""
    global _uso
    while True:
        _uso = round(psutil.cpu_percent(interval=3))


def uso_agora():
    return {"processador": _uso, "memoria": round(psutil.virtual_memory().percent)}


def abrir(o_que):
    alvo = ABRIR[o_que]
    if alvo.startswith("shell:"):
        import subprocess

        subprocess.Popen(["explorer.exe", alvo])
    else:
        os.startfile(alvo)
