"""Armazenamento local: tudo fica em %USERPROFILE%\\.assistente-braz\\dados."""
import base64
import ctypes
import json
import logging
import os
import threading
import uuid
from ctypes import wintypes
from datetime import datetime, timedelta
from pathlib import Path

PASTA = Path(os.environ.get("BRAZ_DADOS") or Path.home() / ".assistente-braz" / "dados")
_trava = threading.RLock()

PADRAO = {
    "config": {"modelo": "auto", "pesquisa_web": True, "chave": "", "chave_openai": "", "acesso_total": False,
               "nome": "", "cidade": None, "preferida": "", "copiados": False},
    "lembretes": [],
    "memorias": [],
    "contatos": [],
    "conversas": [],
    "tarefas": [],
    "habitos": [],
    "timers": [],
    "rotinas": [],
    "atalhos": [],
    "email": {},
    "conexoes": {},
    "trava": {},
    "progresso": {"pontos": 0},
}


def _ler(nome):
    """Lê o arquivo; se estiver estragado (queda de energia), guarda uma cópia dele e usa a versão anterior."""
    arq, padrao = PASTA / f"{nome}.json", json.loads(json.dumps(PADRAO[nome]))
    for tentativa in (arq, PASTA / f"{nome}.anterior.json"):
        if not tentativa.exists():
            continue
        try:
            valor = json.loads(tentativa.read_text(encoding="utf-8"))
            if isinstance(valor, type(padrao)):
                return valor
        except ValueError:
            pass
        logging.error("arquivo estragado: %s", tentativa.name)
        if tentativa == arq:
            os.replace(arq, PASTA / f"{nome}.estragado.json")
    return padrao


def _gravar(nome, valor):
    PASTA.mkdir(parents=True, exist_ok=True)
    tmp = PASTA / f"{nome}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(valor, ensure_ascii=False, indent=1))
        f.flush()
        os.fsync(f.fileno())
    arq = PASTA / f"{nome}.json"
    if arq.exists():
        os.replace(arq, PASTA / f"{nome}.anterior.json")
    os.replace(tmp, arq)


def ler(nome):
    with _trava:
        return _ler(nome)


def novo_id():
    return uuid.uuid4().hex[:10]


def adicionar(nome, item):
    with _trava:
        lista = _ler(nome)
        item = {"id": novo_id(), **item}
        lista.append(item)
        _gravar(nome, lista)
        return item


def remover(nome, id_):
    with _trava:
        lista = _ler(nome)
        nova = [i for i in lista if i["id"] != id_]
        _gravar(nome, nova)
        return len(nova) != len(lista)


# ---------- configuração e chave (cifrada pelo Windows, DPAPI) ----------

class _Blob(ctypes.Structure):
    _fields_ = [("tam", wintypes.DWORD), ("dados", ctypes.POINTER(ctypes.c_char))]


def _dpapi(funcao, entrada: bytes) -> bytes:
    buf = ctypes.create_string_buffer(entrada, len(entrada))
    origem = _Blob(len(entrada), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    destino = _Blob()
    f = getattr(ctypes.windll.crypt32, funcao)
    if not f(ctypes.byref(origem), None, None, None, None, 1, ctypes.byref(destino)):
        raise OSError("O Windows não conseguiu proteger ou ler a chave.")
    try:
        return ctypes.string_at(destino.dados, destino.tam)
    finally:
        kernel = ctypes.windll.kernel32
        kernel.LocalFree.argtypes = [ctypes.c_void_p]
        kernel.LocalFree(destino.dados)


CAMPO_CHAVE = {"claude": "chave", "openai": "chave_openai", "gemini": "chave_gemini", "groq": "chave_groq"}


def salvar_config(mudancas):
    with _trava:
        cfg = _ler("config")
        for campo in ("modelo", "pesquisa_web", "acesso_total", "nome", "cidade", "preferida", "copiados", "whatsapp", "sempre_ouvir", "atualizar_sozinho", "ia_pronta"):
            if campo in mudancas:
                cfg[campo] = mudancas[campo]
        if "chave" in mudancas:
            chave = mudancas["chave"].strip()
            cfg[CAMPO_CHAVE[mudancas.get("provedor", "claude")]] = (
                base64.b64encode(_dpapi("CryptProtectData", chave.encode())).decode() if chave else ""
            )
        _gravar("config", cfg)


def chave_api(provedor="claude"):
    cifrada = ler("config").get(CAMPO_CHAVE[provedor])
    if cifrada:
        return _dpapi("CryptUnprotectData", base64.b64decode(cifrada)).decode()
    return None


def salvar_email(endereco, senha):
    with _trava:
        _gravar("email", {"endereco": endereco, "senha": base64.b64encode(_dpapi("CryptProtectData", senha.encode())).decode()} if endereco else {})


def conta_email():
    c = ler("email")
    return (c["endereco"], _dpapi("CryptUnprotectData", base64.b64decode(c["senha"])).decode()) if c.get("senha") else None


def salvar_conexao(nome, segredo, mostra=""):
    with _trava:
        todas = _ler("conexoes")
        todas.pop(nome, None)
        if segredo:
            todas[nome] = {"mostra": mostra, "segredo": base64.b64encode(_dpapi("CryptProtectData", json.dumps(segredo).encode())).decode()}
        _gravar("conexoes", todas)
        if not segredo:  # a cópia anterior ainda teria a chave
            _gravar("conexoes", todas)


def abrir_segredo(cifrado):
    return json.loads(_dpapi("CryptUnprotectData", base64.b64decode(cifrado)))


# ---------- conversas ----------

def obter_conversa(id_):
    return next((c for c in ler("conversas") if c["id"] == id_), None)


def registrar_troca(id_, pergunta, resposta):
    """Guarda a troca e devolve o id da conversa (cria uma se preciso)."""
    with _trava:
        lista = _ler("conversas")
        conversa = next((c for c in lista if c["id"] == id_), None)
        if conversa is None:
            conversa = {"id": novo_id(), "titulo": pergunta[:48], "mensagens": []}
        else:
            lista.remove(conversa)
        conversa["mensagens"] += [
            {"de": "voce", "texto": pergunta},
            {"de": "braz", "texto": resposta},
        ]
        lista.insert(0, conversa)
        _gravar("conversas", lista)
        return conversa["id"]


# ---------- lembretes ----------

def criar_lembrete(texto, quando: datetime, diario=False):
    return adicionar(
        "lembretes",
        {"texto": texto, "quando": quando.isoformat(timespec="seconds"), "diario": bool(diario)},
    )


def colher_vencidos(agora: datetime):
    """Retira os lembretes vencidos; os diários são reagendados."""
    with _trava:
        lista = _ler("lembretes")
        vencidos, restantes = [], []
        for item in lista:
            quando = datetime.fromisoformat(item["quando"])
            if quando > agora:
                restantes.append(item)
                continue
            vencidos.append(dict(item))
            if item["diario"]:
                while quando <= agora:
                    quando += timedelta(days=1)
                restantes.append({**item, "quando": quando.isoformat(timespec="seconds")})
        if vencidos:
            _gravar("lembretes", restantes)
        return vencidos


# ---------- tarefas, hábitos, timers e pontos ----------

def pontuar(pontos):
    with _trava:
        p = _ler("progresso")
        p["pontos"] = max(0, p["pontos"] + pontos)
        _gravar("progresso", p)


def marcar_tarefa(id_, feita):
    with _trava:
        lista = _ler("tarefas")
        item = next((i for i in lista if i["id"] == id_), None)
        if item is None or bool(item["feita"]) == feita:
            return item
        item["feita"] = datetime.now().isoformat(timespec="seconds") if feita else ""
        _gravar("tarefas", lista)
        pontuar(10 if feita else -10)
        return item


def marcar_habito(id_, feito, hoje=None):
    dia = (hoje or datetime.now().date()).isoformat()
    with _trava:
        lista = _ler("habitos")
        item = next((i for i in lista if i["id"] == id_), None)
        if item is None or (dia in item["dias"]) == feito:
            return item
        item["dias"] = item["dias"] + [dia] if feito else [d for d in item["dias"] if d != dia]
        _gravar("habitos", lista)
        pontuar(5 if feito else -5)
        return item


def sequencia(dias, hoje):
    """Dias seguidos até hoje; hoje ainda sem marcar não quebra a sequência."""
    feitos, d, n = set(dias), hoje, 0
    if d.isoformat() not in feitos:
        d -= timedelta(days=1)
    while d.isoformat() in feitos:
        n, d = n + 1, d - timedelta(days=1)
    return n


def criar_timer(segundos, texto=""):
    fim = datetime.now() + timedelta(seconds=segundos)
    return adicionar("timers", {"texto": texto, "fim": fim.isoformat(timespec="milliseconds"), "total": segundos})


def colher_timers(agora: datetime):
    with _trava:
        lista = _ler("timers")
        prontos = [i for i in lista if datetime.fromisoformat(i["fim"]) <= agora]
        if prontos:
            _gravar("timers", [i for i in lista if i not in prontos])
        return prontos
