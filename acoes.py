"""Ações no computador. Nada aqui apaga arquivos nem envia mensagens sozinho."""
import ctypes
import difflib
import io
import json
import os
import re
import subprocess
import threading
import unicodedata
import webbrowser
import winreg
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, quote_plus, urlparse

import dados

SEM_JANELA = subprocess.CREATE_NO_WINDOW

SITES = {
    "youtube": "https://www.youtube.com",
    "gmail": "https://mail.google.com",
    "google": "https://www.google.com",
    "google maps": "https://maps.google.com",
    "maps": "https://maps.google.com",
    "agenda": "https://calendar.google.com",
    "drive": "https://drive.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "instagram": "https://www.instagram.com",
    "facebook": "https://www.facebook.com",
    "linkedin": "https://www.linkedin.com",
    "netflix": "https://www.netflix.com",
    "spotify": "https://open.spotify.com",
    "claude": "https://claude.ai",
}
ATALHOS = {
    "configuracoes": "ms-settings:",
    "explorador": "explorer.exe",
    "explorador de arquivos": "explorer.exe",
    "arquivos": "explorer.exe",
    "calculadora": "calc.exe",
    "bloco de notas": "notepad.exe",
    "gerenciador de tarefas": "taskmgr.exe",
    "navegador": "https://www.google.com",
}
PASTAS = {
    "downloads": "{374DE290-123F-4565-9164-39C4925E467B}",
    "documentos": "Personal",
    "imagens": "My Pictures",
    "area de trabalho": "Desktop",
}


def sem_acento(texto):
    """Minúsculas sem acento, mantendo um caractere por caractere."""
    return "".join(unicodedata.normalize("NFD", c)[0] for c in texto).lower()


def _powershell(comando):
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command",
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $ErrorActionPreference='Stop'; " + comando],
        capture_output=True, encoding="utf-8", errors="replace", timeout=30, creationflags=SEM_JANELA,
    )
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[:300] or "Falha no PowerShell.")
    return r.stdout


# ---------- aplicativos ----------

_apps = None
_trava_apps = threading.Lock()


def listar_apps():
    global _apps
    with _trava_apps:
        if _apps is None:
            itens = json.loads(_powershell("@(Get-StartApps) | ConvertTo-Json -Compress") or "[]")
            itens = itens if isinstance(itens, list) else [itens]
            _apps = [
                (i["Name"], i["AppID"]) for i in itens
                if not re.search(r"desinstal|uninstall", i["Name"], re.I)
            ]
        return _apps


def achar_app(nome):
    alvo = sem_acento(nome).strip()
    palavras = set(alvo.split())
    melhor, nota_melhor = None, 0
    for app in listar_apps():
        n = sem_acento(app[0])
        if n == alvo:
            nota = 2
        elif palavras and palavras <= set(re.findall(r"\w+", n)):
            nota = 1 + len(alvo) / (len(n) + 1)
        else:
            nota = difflib.SequenceMatcher(None, alvo, n).ratio()
            nota = nota if nota >= 0.82 else 0
        if nota > nota_melhor:
            melhor, nota_melhor = app, nota
    return melhor


def pasta_windows(nome):
    with winreg.OpenKey(
        winreg.HKEY_CURRENT_USER,
        r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders",
    ) as k:
        return Path(os.path.expandvars(winreg.QueryValueEx(k, PASTAS[nome])[0]))


def abrir(nome):
    """Abre app, pasta conhecida ou site conhecido. Devolve a frase ou None."""
    import extras

    if r := extras.abrir_atalho(nome):
        return r
    alvo = sem_acento(nome).strip(" .!?")
    alvo = re.sub(r"^(o|a|os|as|meu|minha)\s+", "", alvo)
    pasta = re.sub(r"^pasta\s+(de\s+|da\s+|do\s+)?", "", alvo)
    if pasta in PASTAS:
        os.startfile(pasta_windows(pasta))
        return f"Abrindo a pasta {pasta}."
    if alvo in ATALHOS:
        os.startfile(ATALHOS[alvo])
        return f"Abrindo {nome.strip(' .!?')}."
    app = achar_app(alvo)
    if app:
        subprocess.Popen(["explorer.exe", "shell:AppsFolder\\" + app[1]])
        return f"Abrindo {app[0]}."
    if alvo in SITES:
        webbrowser.open(SITES[alvo])
        return f"Abrindo {nome.strip(' .!?')}."
    return None


def abrir_site(url):
    if not re.match(r"^[a-z]+:", url, re.I):
        url = "https://" + url
    if urlparse(url).scheme not in ("http", "https") or not urlparse(url).netloc:
        raise ValueError("Só abro endereços http ou https.")
    webbrowser.open(url)
    return f"Abrindo {urlparse(url).netloc}."


def pesquisar(termo, onde="google"):
    base = {
        "google": "https://www.google.com/search?q=",
        "youtube": "https://www.youtube.com/results?search_query=",
    }[onde]
    webbrowser.open(base + quote_plus(termo))
    return f"Pesquisando {termo} no {onde.capitalize() if onde == 'google' else 'YouTube'}."


# ---------- som, mídia, tela ----------

TECLAS = {"mudo": 0xAD, "baixar": 0xAE, "aumentar": 0xAF, "proxima": 0xB0, "anterior": 0xB1, "pausar": 0xB3}


def _tecla(nome, vezes=1):
    for _ in range(vezes):
        ctypes.windll.user32.keybd_event(TECLAS[nome], 0, 0, 0)
        ctypes.windll.user32.keybd_event(TECLAS[nome], 0, 2, 0)


def volume(acao, valor=None):
    """acao: aumentar, baixar, definir, mudo ou com_som. Cada toque de tecla vale 2%."""
    if acao == "definir":
        import servicos

        valor = max(0, min(100, int(valor)))
        try:
            servicos.definir_volume(valor)
        except Exception:  # sem acesso direto ao som, usa as teclas do teclado
            _tecla("baixar", 50)
            _tecla("aumentar", round(valor / 2))
        return f"Volume em {valor}%."
    if acao in ("mudo", "com_som"):
        import servicos

        servicos.mudo(acao == "mudo")
        return "Som desligado." if acao == "mudo" else "Som ligado."
    _tecla(acao, max(1, round((valor or 10) / 2)))
    return "Volume aumentado." if acao == "aumentar" else "Volume reduzido."


def midia(acao, querer=None):
    """querer: "tocar" ou "parar", para não fazer o contrário; a tecla do Windows só alterna."""
    if querer:
        import servicos

        m = servicos.musica  # None: o Windows não informou, então vale a tecla
        if m and bool(m["tocando"]) == (querer == "tocar"):
            return "Já está tocando." if m["tocando"] else "A música já está pausada."
    _tecla(acao)
    return {"pausar": "Feito.", "proxima": "Próxima faixa.", "anterior": "Faixa anterior."}[acao]


def brilho(valor):
    valor = max(5, min(100, int(valor)))
    try:
        _powershell(
            "Get-CimInstance -Namespace root/WMI -ClassName WmiMonitorBrightnessMethods | "
            f"Invoke-CimMethod -MethodName WmiSetBrightness -Arguments @{{Timeout=1;Brightness={valor}}}"
        )
    except RuntimeError:
        return "Este monitor não permite ajustar o brilho pelo Windows."
    return f"Brilho em {valor}%."


def imagem_da_tela():
    from PIL import ImageGrab

    return ImageGrab.grab()


def print_da_tela():
    pasta = pasta_windows("imagens") / "Assistente Braz"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"tela-{datetime.now():%Y-%m-%d-%H%M%S}.png"
    imagem_da_tela().save(arq)
    return f"Print salvo em {arq}."


def tela_em_jpeg():
    img = imagem_da_tela().convert("RGB")
    img.thumbnail((1568, 1568))
    saida = io.BytesIO()
    img.save(saida, "JPEG", quality=85)
    return saida.getvalue()


def bloquear():
    ctypes.windll.user32.LockWorkStation()
    return "Computador bloqueado."


# ---------- WhatsApp ----------

def whatsapp(contato, mensagem):
    """Prepara a mensagem; quem aperta enviar é sempre a pessoa."""
    alvo = sem_acento(contato).strip()
    achado = next((c for c in dados.ler("contatos") if sem_acento(c["nome"]) == alvo), None)
    digitos = re.sub(r"\D", "", achado["telefone"] if achado else contato)
    if len(digitos) >= 10:
        webbrowser.open(f"https://wa.me/{digitos}?text={quote(mensagem)}")
        return f"Mensagem para {contato} pronta no WhatsApp. Confira e aperte enviar."
    webbrowser.open(f"https://wa.me/?text={quote(mensagem)}")
    return f"Não tenho o número de {contato}. Abri o WhatsApp com o texto pronto: escolha o contato e envie."
