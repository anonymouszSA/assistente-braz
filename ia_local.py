"""IA que vem junto com o Braz, na pasta "ia" ao lado do aplicativo. Sem a pasta, usa o Ollama do PC."""
import ctypes
import logging
import os
import socket
import subprocess
import threading
from ctypes import wintypes
from pathlib import Path

PASTA = Path(os.environ.get("BRAZ_IA") or Path(__file__).resolve().parent.parent / "ia")
PROGRAMA = PASTA / "ollama.exe"
PORTA = 47824
_processo = None
_grupo = None
_trava = threading.Lock()
sem_placa = False  # descoberto na partida: sem placa de vídeo, mandamos menos coisa para a IA


def embutida():
    return PROGRAMA.exists()


def endereco():
    return f"http://127.0.0.1:{PORTA if embutida() else 11434}/v1"


class _Limites(ctypes.Structure):
    _fields_ = [("a", ctypes.c_int64 * 2), ("bandeiras", wintypes.DWORD), ("b", ctypes.c_size_t * 2), ("c", wintypes.DWORD), ("d", ctypes.c_size_t),
                ("e", wintypes.DWORD * 2), ("f", ctypes.c_uint64 * 6), ("g", ctypes.c_size_t * 4)]


def _prender(processo):
    """Se o Braz fechar ou travar, o Windows encerra a IA junto."""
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
        if not embutida() or _processo and _processo.poll() is None:
            return
        with socket.socket() as s:
            if s.connect_ex(("127.0.0.1", PORTA)) == 0:
                logging.error("ia: a porta %s já está em uso", PORTA)
                return
        ambiente = {**{k: v for k, v in os.environ.items() if not k.upper().startswith("OLLAMA_")},
                    "OLLAMA_HOST": f"127.0.0.1:{PORTA}", "OLLAMA_MODELS": str(PASTA / "modelos"), "OLLAMA_VULKAN": "1", "OLLAMA_NO_CLOUD": "1",
                    "OLLAMA_KEEP_ALIVE": "10m", "OLLAMA_NUM_PARALLEL": "1", "OLLAMA_MAX_LOADED_MODELS": "1", "OLLAMA_NOPRUNE": "1"}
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
