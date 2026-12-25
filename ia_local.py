"""IA que vem junto com o Kon, na pasta "ia" ao lado do aplicativo. Sem a pasta, usa o Ollama do PC."""
import ctypes
import hashlib
import logging
import os
import shutil
import socket
import subprocess
import threading
import time
import urllib.error
import urllib.request
import winreg
from ctypes import wintypes
from pathlib import Path

PASTA = Path(os.environ.get("BRAZ_IA") or Path(__file__).resolve().parent.parent / "ia")
PROGRAMA = PASTA / "ollama.exe"
PORTA = 47824
_processo = None
_grupo = None
_trava = threading.Lock()
sem_placa = False  # descoberto na partida: sem placa de vídeo, mandamos menos coisa para a IA


# O instalador traz só o programa; o modelo vem do repositório oficial do Ollama e só vale se a assinatura bater.
OFICIAL = "https://registry.ollama.ai/v2/library/{}/blobs/sha256:"
# "completa" é o Qwen3.5 4B sem a parte de imagens: obedece melhor que a 8B antiga e ocupa metade da placa. Mas relê uns mil pedaços de texto a cada
# pedido: 0,3 s na placa de vídeo, 20 s só no processador. Por isso os PCs sem placa ficam com a "leve" (Qwen3 4B), que não relê.
# "completa_antiga" (Qwen3 8B) não é mais oferecida, mas continua funcionando para quem já a tem.
MODELOS = {"leve": {"nome": "Leve", "origem": "qwen3", "tamanho": 2497280480, "soma": "85e4a5b7b8ef0e48af0e8658f5aaab9c2324c76c1641493f4d1e25fce54b18b9"},
           "completa": {"nome": "Completa", "origem": "qwen3.5", "tamanho": 2648593216, "soma": "a9d0a3e1d8c91732a3812becd31f8d4a8ff57414903f226306069f0437e2ac50"},
           "completa_antiga": {"nome": "Completa antiga", "origem": "qwen3", "tamanho": 5225374496, "soma": "a3de86cd1c132c822487ededd47a324c50491393e6565cd14bafa40d0b8e686f"}}
BLOBS = PASTA / "modelos" / "blobs"
MANIFESTO = PASTA / "modelos" / "manifests-v2" / "ollama.com" / "library" / "braz" / "latest"
_baixa = {"fase": "", "qual": "", "feito": 0, "erro": ""}
_trava_baixa = threading.Lock()


def _blob(qual):
    return BLOBS / ("sha256-" + MODELOS[qual]["soma"])


def modelo_pronto():
    """Qual modelo está instalado por inteiro, ou vazio."""
    try:
        texto = MANIFESTO.read_text(encoding="utf-8")
        return next((q for q, m in MODELOS.items() if m["soma"] in texto and _blob(q).stat().st_size == m["tamanho"]), "")
    except OSError:
        return ""


def situacao():
    if not embutida():
        return None
    pronto, qual = modelo_pronto(), _baixa["qual"]
    total = MODELOS[qual]["tamanho"] if qual else 0
    return {**_baixa, "pronto": pronto, "total": total, "porcento": int(_baixa["feito"] * 100 / total) if total else 0, "indicado": indicado(),
            "modelos": {q: {"nome": m["nome"], "gb": round(m["tamanho"] / 1e9, 1)} for q, m in MODELOS.items()}}


def recado():
    """O que dizer a quem conversa antes de a IA estar pronta."""
    s = situacao()
    if s["fase"] == "erro":
        return f"Ainda não consegui baixar a minha inteligência: {s['erro']}. Vou tentar de novo. Lembretes, contas, volume e música já funcionam."
    return f"Ainda estou baixando a minha inteligência: {s['porcento']}% pronto. Isso acontece só uma vez. Lembretes, contas, volume e música já funcionam."


def _placa_gb():
    """Memória da maior placa de vídeo, pelo registro do Windows."""
    maior, base = 0, r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for i in range(12):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{base}\\{i:04d}") as k:
                maior = max(maior, int(winreg.QueryValueEx(k, "HardwareInformation.qwMemorySize")[0]))
        except (OSError, TypeError, ValueError):
            pass
    return maior / 1024**3


_indicado = ""


def indicado():
    """A completa usa uns 3 GB da placa de vídeo, então pede uma de 6 GB; para os outros PCs, a leve."""
    global _indicado
    _indicado = _indicado or ("completa" if _placa_gb() >= 5.5 else "leve")
    return _indicado


def baixar(qual=""):
    """Baixa o modelo em segundo plano. Continua de onde parou, mesmo depois de fechar o Kon."""
    qual = qual or indicado()
    if qual not in MODELOS:
        raise ValueError("Modelo inválido.")
    if embutida() and modelo_pronto() != qual:
        if not _trava_baixa.acquire(blocking=False):
            raise ValueError("Já estou baixando uma inteligência. Espere terminar.")
        _baixa.update(fase="baixando", qual=qual, feito=0, erro="")
        threading.Thread(target=_baixar_ate_conseguir, args=(qual,), daemon=True).start()


def _baixar_ate_conseguir(qual):
    try:
        espera = 5
        while True:
            try:
                _baixar(qual)
                _baixa.update(fase="", qual="", feito=0, erro="")
                return
            except Exception as e:
                logging.error("ia: download: %s", e)
                _baixa.update(fase="erro", erro=str(e) if isinstance(e, ValueError) else "a internet falhou no meio do caminho")
            time.sleep(espera)
            espera = min(espera * 2, 300)
    finally:
        _trava_baixa.release()


def _baixar(qual):
    m, final = MODELOS[qual], _blob(qual)
    receita = PASTA / "receitas" / qual  # os arquivos pequenos, que dizem como o Kon usa o modelo
    receita_manifesto = receita / MANIFESTO.relative_to(PASTA / "modelos")
    if not receita_manifesto.exists() or m["soma"] not in receita_manifesto.read_text(encoding="utf-8"):
        raise ValueError("falta a receita dessa inteligência; atualize o Kon")  # antes de baixar gigabytes que não serviriam
    parcial = final.with_suffix(".baixando")
    BLOBS.mkdir(parents=True, exist_ok=True)
    if not (final.exists() and final.stat().st_size == m["tamanho"]):
        feito = parcial.stat().st_size if parcial.exists() else 0
        if shutil.disk_usage(BLOBS).free < m["tamanho"] - feito + 1024**3:
            raise ValueError(f"falta espaço no disco, preciso de {round((m['tamanho'] - feito) / 1e9) + 1} GB livres")
        _baixa.update(fase="baixando", feito=feito, erro="")
        if feito < m["tamanho"]:
            pedido = urllib.request.Request(OFICIAL.format(m["origem"]) + m["soma"], headers={"User-Agent": "AssistenteBraz", **({"Range": f"bytes={feito}-"} if feito else {})})
            with urllib.request.urlopen(pedido, timeout=60) as r, open(parcial, "ab" if r.status == 206 else "wb") as f:
                feito = f.tell()
                while bloco := r.read(1 << 20):
                    f.write(bloco)
                    feito += len(bloco)
                    _baixa["feito"] = feito
            if feito < m["tamanho"]:
                raise OSError("o download parou antes do fim")
        _baixa["fase"] = "conferindo"
        with open(parcial, "rb") as f:
            certo = hashlib.file_digest(f, "sha256").hexdigest() == m["soma"]
        if not certo:
            parcial.unlink()
            raise ValueError("o arquivo veio danificado")
    _baixa["fase"] = "conferindo"
    parar()
    if parcial.exists():
        os.replace(parcial, final)
    shutil.copytree(receita, PASTA / "modelos", dirs_exist_ok=True, ignore=shutil.ignore_patterns("manifests-v2"))
    MANIFESTO.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(receita_manifesto, MANIFESTO)  # por último: é ele que diz que está pronto
    for outro in MODELOS:
        if outro != qual:
            _blob(outro).unlink(missing_ok=True)
            _blob(outro).with_suffix(".baixando").unlink(missing_ok=True)
    iniciar()


def embutida():
    return PROGRAMA.exists()


def endereco():
    return f"http://127.0.0.1:{PORTA if embutida() else 11434}/v1"


class _Limites(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64 * 2), ("bandeiras", wintypes.DWORD), ("b", ctypes.c_size_t * 2), ("c", wintypes.DWORD), ("d", ctypes.c_size_t),
                ("e", wintypes.DWORD * 2), ("f", ctypes.c_uint64 * 6), ("g", ctypes.c_size_t * 4)]


def _prender(processo):
    """Se o Kon fechar ou travar, o Windows encerra a IA junto."""
    global _grupo
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wintypes.HANDLE
    k.SetInformationJobObject.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]
    k.AssignProcessToJobObject.argtypes = [wintypes.HANDLE, wintypes.HANDLE]
    if not _grupo:
        _grupo = k.CreateJobObjectW(None, None)
        limites = _Limites(bandeiras=0x2000)  # encerrar os processos quando o grupo fechar
        if not k.SetInformationJobObject(_grupo, 9, ctypes.byref(limites), ctypes.sizeof(limites)):
            logging.error("ia: não consegui limitar o grupo (%s)", ctypes.get_last_error())
    if not k.AssignProcessToJobObject(_grupo, int(processo._handle)):
        logging.error("ia: não consegui prender o processo (%s)", ctypes.get_last_error())


def iniciar():
    """Liga a IA embutida, se ela ainda não estiver ligada."""
    global _processo
    with _trava:
        if not embutida() or not modelo_pronto() or _processo and _processo.poll() is None:
            return
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORTA)) == 0:
                logging.error("ia: a porta %s já está em uso", PORTA)
                return
        ambiente = {**{k: v for k, v in os.environ.items() if not k.upper().startswith("OLLAMA_")},
                    "OLLAMA_HOST": f"127.0.0.1:{PORTA}", "OLLAMA_MODELS": str(PASTA / "modelos"), "OLLAMA_VULKAN": "1", "OLLAMA_NO_CLOUD": "1",
                    "OLLAMA_KEEP_ALIVE": "10m", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_NOPRUNE": "1",
                    # a memória da conversa em 8 bits ocupa metade (1,2 GB -> 0,6 GB na completa antiga), sem piorar a bancada
                    "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0"}
        _processo = subprocess.Popen([str(PROGRAMA), "serve"], env=ambiente, cwd=PASTA, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.PIPE, creationflags=subprocess.CREATE_NO_WINDOW)
        _prender(_processo)
        threading.Thread(target=_acompanhar, args=(_processo.stderr,), daemon=True).start()


def _acompanhar(saida):
    """Lê o registro da IA para saber se há placa de vídeo. Nada é guardado."""
    global sem_placa
    for linha in saida:
        if b"inference compute" in linha:
            sem_placa = b"library=cpu" in linha


def parar():
    if _processo and _processo.poll() is None:
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(_processo.pid)], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
