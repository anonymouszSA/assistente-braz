"""Interromper um pedido no meio: corta a conversa com a IA, encerra o comando em andamento e não começa o próximo passo."""
import logging
import threading
from collections import deque
from contextlib import contextmanager

_local = threading.local()
_trava = threading.Lock()
_ativos = {}
_adiantados = deque(maxlen=20)  # a ordem de parar pode chegar antes do pedido


class Parado(BaseException):
    """Não é um erro comum: precisa atravessar os "except Exception" das ferramentas até o fim do pedido."""


class _Pedido:
    def __init__(self):
        self.parou = False
        self.parcial = ""  # o que a IA já escreveu, para a voz começar antes do fim
        self.ao_parar = []


@contextmanager
def pedido(id_):
    """Tudo o que roda aqui dentro, nesta thread, pode ser interrompido por parar(id_)."""
    p = _Pedido()
    with _trava:
        _ativos[id_] = p
        p.parou = id_ in _adiantados
    _local.atual = p
    try:
        yield p
    finally:
        _local.atual = None
        with _trava:
            _ativos.pop(id_, None)


def parar(id_):
    with _trava:
        p = _ativos.get(id_)
        if not p:
            _adiantados.append(id_)
            return
        p.parou, chamar = True, list(p.ao_parar)
    for f in chamar:
        _chamar(f)


def _chamar(f):
    try:
        f()
    except Exception:
        logging.exception("parar")


def parou():
    p = getattr(_local, "atual", None)
    return bool(p and p.parou)


def ao_vivo():
    return getattr(_local, "atual", None) is not None


def publicar(texto):
    p = getattr(_local, "atual", None)
    if p:
        p.parcial = texto


def parcial(id_):
    with _trava:
        p = _ativos.get(id_)
    return p.parcial if p else ""


def conferir():
    if parou():
        raise Parado


@contextmanager
def ao_parar(f):
    """Enquanto estiver aqui dentro, parar o pedido também chama f."""
    p = getattr(_local, "atual", None)
    if not p:
        yield
        return
    with _trava:
        p.ao_parar.append(f)
        ja = p.parou
    try:
        if ja:
            _chamar(f)
        yield
    finally:
        with _trava:
            p.ao_parar.remove(f)
