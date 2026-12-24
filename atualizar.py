"""Atualização do Braz instalado: procura no GitHub, baixa, confere e troca os arquivos. A IA e os dados da pessoa ficam onde estão."""
import hashlib
import json
import logging
import os
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

import dados

VERSAO = "1.1.0"
REPO = "anonymouszSA/assistente-braz"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
ORIGEM = f"https://github.com/{REPO}/releases/download/"
ARQUIVO = "Instalar-Assistente-Braz.exe"
INSTALADO = Path(__file__).resolve().parent.parent
PASTA = dados.PASTA / "atualizacao"
_trava = threading.Lock()
_estado = {"fase": "", "nova": "", "porcento": 0, "erro": "", "novidades": ""}


def instalado():
    """Só a cópia feita pelo instalador se atualiza; quem roda pelo código usa o Git."""
    return (INSTALADO / "braz.instalado").exists()


def _numeros(v):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", v or "")
    return tuple(map(int, m.groups())) if m else ()


def situacao():
    return {**_estado, "versao": VERSAO, "instalado": instalado(), "sozinho": dados.ler("config").get("atualizar_sozinho", True) is True}


def _abrir(url, espera=20):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "AssistenteBraz", "Accept": "application/vnd.github+json"}), timeout=espera)


def procurar():
    """Devolve a versão nova, ou None se esta já é a última."""
    with _abrir(API) as r:
        ultima = json.load(r)
    if _numeros(ultima["tag_name"]) <= _numeros(VERSAO):
        return None
    item = next((a for a in ultima["assets"] if a["name"] == ARQUIVO), None)
    if not item:
        return None
    soma = (item.get("digest") or "").removeprefix("sha256:")
    if not re.fullmatch(r"[0-9a-f]{64}", soma) or not item["browser_download_url"].startswith(ORIGEM):
        raise ValueError("a versão nova veio sem assinatura para conferir")
    return {"versao": ultima["tag_name"].lstrip("v"), "url": item["browser_download_url"], "tamanho": item["size"], "soma": soma, "novidades": (ultima.get("body") or "")[:600]}


def _soma(arq):
    with open(arq, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _baixar(nova):
    PASTA.mkdir(parents=True, exist_ok=True)
    final, parcial = PASTA / ARQUIVO, PASTA / "baixando.tmp"
    if not (final.exists() and _soma(final) == nova["soma"]):
        with _abrir(nova["url"], 60) as r, open(parcial, "wb") as f:
            feito = 0
            while bloco := r.read(1 << 18):
                feito += len(bloco)
                if feito > nova["tamanho"]:
                    raise ValueError("o arquivo veio maior que o esperado")
                f.write(bloco)
                _estado["porcento"] = int(feito * 100 / nova["tamanho"])
        if _soma(parcial) != nova["soma"]:
            parcial.unlink()
            raise ValueError("o arquivo veio danificado")
        os.replace(parcial, final)
    try:
        if json.loads((PASTA / "pronta.json").read_text(encoding="utf-8"))["soma"] == nova["soma"]:
            return  # já estava pronta: mantém a contagem de tentativas
    except (OSError, ValueError, KeyError, TypeError):
        pass
    (PASTA / "pronta.json").write_text(json.dumps({"versao": nova["versao"], "soma": nova["soma"], "tentativas": 0}), encoding="utf-8")


def verificar(baixar=True):
    """Procura e, se houver versão nova, deixa baixada. Devolve a situação."""
    if not _trava.acquire(blocking=False):
        return situacao()
    try:
        _estado.update(fase="procurando", erro="")
        nova = procurar()
        if not nova:
            _estado.update(fase="em dia", nova="")
        else:
            _estado.update(fase="disponível", nova=nova["versao"], novidades=nova["novidades"], porcento=0)
            if baixar and instalado():
                _estado["fase"] = "baixando"
                _baixar(nova)
                _estado["fase"] = "pronta"
    except Exception as e:
        logging.error("atualização: %s", e)
        _estado.update(fase="erro", erro=str(e) if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError) else "sem conexão com o GitHub")
    finally:
        _trava.release()
    return situacao()


def aplicar():
    """Abre o instalador baixado, que fecha o Braz, troca os arquivos e o abre de novo."""
    if not instalado():
        raise ValueError("Esta cópia roda pelo código, sem instalador.")
    aviso = PASTA / "pronta.json"
    try:
        pronta = json.loads(aviso.read_text(encoding="utf-8"))
        certo = _numeros(pronta["versao"]) > _numeros(VERSAO) and _soma(PASTA / ARQUIVO) == pronta["soma"]
    except (OSError, ValueError, KeyError):
        certo = False
    if not certo:
        raise ValueError("A atualização ainda não foi baixada.")
    pronta.update(tentativas=pronta["tentativas"] + 1, quando=time.time())
    aviso.write_text(json.dumps(pronta), encoding="utf-8")
    subprocess.Popen([str(PASTA / ARQUIVO), "/silencioso", "/atualizar", f"/pasta={INSTALADO}", f"/registro={PASTA / 'resultado.txt'}"],
                     cwd=PASTA, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)


def ao_abrir():
    """Antes de abrir a janela: instala o que já está baixado. Devolve True se o Braz deve sair para ser trocado."""
    if not instalado() or not situacao()["sozinho"]:
        return False
    try:
        pronta = json.loads((PASTA / "pronta.json").read_text(encoding="utf-8"))
        if _numeros(pronta["versao"]) <= _numeros(VERSAO):  # já foi instalada: limpa
            for nome in ("pronta.json", ARQUIVO, "resultado.txt"):
                (PASTA / nome).unlink(missing_ok=True)
            return False
        if pronta["tentativas"] >= 3 or time.time() - pronta.get("quando", 0) < 3600:  # se falhou agora há pouco, abre normalmente
            return False
        aplicar()
        return True
    except (OSError, ValueError, KeyError, TypeError):
        return False


def vigiar(avisar):
    """De tempos em tempos procura uma versão nova e avisa uma vez."""
    avisada = ""
    time.sleep(90)
    while instalado():
        if situacao()["sozinho"] and verificar()["fase"] == "pronta" and avisada != _estado["nova"]:
            avisada = _estado["nova"]
            avisar(avisada)
        time.sleep(6 * 3600)
