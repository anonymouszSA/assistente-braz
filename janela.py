"""A ilha flutuante: recorta a janela do Edge para mostrar só os cartões, sempre por cima.

A janela ocupa a largura da tela, mas o Windows só desenha (e só recebe cliques) dentro do recorte.
"""
import ctypes
import math
import re
import threading
import time
from ctypes import wintypes

u = ctypes.WinDLL("user32", use_last_error=True)
g = ctypes.WinDLL("gdi32")
dwm = ctypes.WinDLL("dwmapi")
for f, args, ret in (
    (u.SetWindowRgn, (wintypes.HWND, wintypes.HANDLE, wintypes.BOOL), ctypes.c_int),
    (u.SetWindowPos, (wintypes.HWND, wintypes.HWND, *[ctypes.c_int] * 4, wintypes.UINT), wintypes.BOOL),
    (u.GetWindowRect, (wintypes.HWND, ctypes.POINTER(wintypes.RECT)), wintypes.BOOL),
    (u.GetWindowLongPtrW, (wintypes.HWND, ctypes.c_int), ctypes.c_ssize_t),
    (u.SetWindowLongPtrW, (wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t), ctypes.c_ssize_t),
    (u.FindWindowExW, (wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR), wintypes.HWND),
    (u.ShowWindow, (wintypes.HWND, ctypes.c_int), wintypes.BOOL),
    (u.SetForegroundWindow, (wintypes.HWND,), wintypes.BOOL),
    (u.PostMessageW, (wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t), wintypes.BOOL),
    (u.IsWindow, (wintypes.HWND,), wintypes.BOOL),
    (g.CreateRoundRectRgn, (ctypes.c_int,) * 6, wintypes.HANDLE),
    (g.CreateRectRgn, (ctypes.c_int,) * 4, wintypes.HANDLE),
    (g.CombineRgn, (wintypes.HANDLE, wintypes.HANDLE, wintypes.HANDLE, ctypes.c_int), ctypes.c_int),
    (g.DeleteObject, (wintypes.HANDLE,), wintypes.BOOL),
    (g.ExtCreateRegion, (ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p), wintypes.HANDLE),
    (g.CreateCompatibleDC, (wintypes.HDC,), wintypes.HDC),
    (g.CreateDIBSection, (wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.c_void_p, wintypes.HANDLE, wintypes.DWORD), wintypes.HANDLE),
    (g.SelectObject, (wintypes.HDC, wintypes.HANDLE), wintypes.HANDLE),
    (u.CreateWindowExW, (wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, *[ctypes.c_int] * 4, wintypes.HWND,
                         wintypes.HANDLE, wintypes.HANDLE, ctypes.c_void_p), wintypes.HWND),
    (u.UpdateLayeredWindow, (wintypes.HWND, wintypes.HDC, ctypes.c_void_p, ctypes.c_void_p, wintypes.HDC, ctypes.c_void_p,
                             wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD), wintypes.BOOL),
    (u.PeekMessageW, (ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.UINT, wintypes.UINT), wintypes.BOOL),
    (u.DispatchMessageW, (ctypes.c_void_p,), ctypes.c_ssize_t),
    (dwm.DwmSetWindowAttribute, (wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD), ctypes.c_long),
):
    f.argtypes, f.restype = args, ret

ALTURA = 860  # altura útil da página, em pixels lógicos
DURACAO = 0.34
_NO_TOPO = wintypes.HWND(-1)
_FERRAMENTA, _NA_BARRA, _MOLDURA = 0x80, 0x40000, 0xC40000

_hwnd = None
_deslocamento = (0, 0)  # canto da página dentro da janela
_atual, _alvo, _origem, _inicio = [], [], [], 0.0
_cores = []
_soltos, _soltos_feitos = [], []  # faixas do robozinho e da escada fora da ilha
COR = "07070b"
_trava = threading.Condition()


def _sem_fundo(h):
    """Desliga o fundo translúcido do Edge, que o Windows pinta na janela inteira, ignorando o recorte."""
    # 38: fundo; 34: linha de borda; 33: cantos arredondados do Windows
    for atributo, valor in ((38, 1), (34, 0xFFFFFFFE), (33, 1)):
        dwm.DwmSetWindowAttribute(h, atributo, ctypes.byref(wintypes.DWORD(valor)), 4)


def _retangulo(h):
    r = wintypes.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    return r


def _procurar(titulo):
    """Primeira janela visível do Edge com esse título."""
    h = None
    while h := u.FindWindowExW(None, h, "Chrome_WidgetWin_1", None):
        texto = ctypes.create_unicode_buffer(200)
        u.GetWindowTextW(h, texto, 200)
        if texto.value.startswith(titulo) and u.IsWindowVisible(h):
            return h
    return None


def preparar(titulo, espera=20):
    """Encontra a janela pelo título, tira da barra de tarefas e a coloca no alto da tela principal."""
    global _hwnd, _deslocamento
    fim = time.monotonic() + espera
    while not (h := _procurar(titulo)):
        if time.monotonic() > fim:
            return False
        time.sleep(0.05)
    u.SetWindowRgn(h, g.CreateRoundRectRgn(0, 0, 0, 0, 0, 0), True)  # nada aparece até a página pedir
    _sem_fundo(h)
    u.ShowWindow(h, 9)
    escala = u.GetDpiForWindow(h) / 96
    u.ShowWindow(h, 0)
    estilo = u.GetWindowLongPtrW(h, -20)
    u.SetWindowLongPtrW(h, -20, (estilo | _FERRAMENTA) & ~_NA_BARRA)
    # Sem moldura, o Windows não põe sombra em volta da área invisível.
    u.SetWindowLongPtrW(h, -16, u.GetWindowLongPtrW(h, -16) & ~_MOLDURA)
    u.ShowWindow(h, 4)
    largura = u.GetSystemMetrics(0)
    u.SetWindowPos(h, _NO_TOPO, 0, 0, largura, round(ALTURA * escala), 0x30)
    time.sleep(0.25)
    pagina = u.FindWindowExW(h, None, "Chrome_RenderWidgetHostHWND", None)
    j, p = _retangulo(h), _retangulo(pagina) if pagina else _retangulo(h)
    dx, dy = p.left - j.left, p.top - j.top
    # A barra de título fica acima da borda da tela.
    u.SetWindowPos(h, _NO_TOPO, -dx, -dy, largura + 2 * dx, round(ALTURA * escala) + dy, 0x10)
    _sem_fundo(h)
    with _trava:
        _hwnd, _deslocamento = h, (dx, dy)
        _atual.clear()
        _trava.notify()
    return True


def viva():
    return bool(_hwnd and u.IsWindow(_hwnd))


def focar():
    if viva():
        u.SetForegroundWindow(_hwnd)


def fechar():
    if viva():
        u.PostMessageW(_hwnd, 0x10, 0, 0)


def fechar_outras(titulo):
    while (h := _procurar(titulo)) and h != _hwnd:
        u.PostMessageW(h, 0x10, 0, 0)
        time.sleep(0.5)


def moldar(cartoes, ja=False, cores=None):
    """cartoes: lista de [x, y, largura, altura, raio] em pixels da tela, relativos à página.

    cores: para cada cartão, a cor em hexadecimal dos quatro cantos, no sentido horário.
    """
    global _alvo, _origem, _inicio, _cores
    cores = cores or [[COR] * 4 for _ in cartoes]
    if len(cores) != len(cartoes) or not all(len(c) == 4 and all(re.fullmatch("[0-9a-f]{6}", x) for x in c) for c in cores):
        raise ValueError("Cor inválida.")
    novo = [[float(v) for v in c] for c in cartoes[:4]]
    if any(len(c) != 5 or not all(map(math.isfinite, c)) for c in novo):
        raise ValueError("Formato inválido.")
    novo = [[max(-4000.0, min(8000.0, v)) for v in c] for c in novo]
    with _trava:
        if novo == _alvo and not ja:
            return
        _alvo, _cores = novo, cores[:4]
        # Um cartão que acaba de surgir cresce a partir do próprio centro.
        _origem = [_atual[i] if i < len(_atual) else [c[0] + c[2] * .2, c[1], c[2] * .6, 0, c[4]]
                   for i, c in enumerate(novo)]
        _inicio = time.perf_counter() - (DURACAO if ja else 0)
        _trava.notify()


def soltar(faixas):
    """Faixas [x, y, largura, altura] visíveis além dos cartões: o robozinho passeando e a escada."""
    global _soltos
    if len(faixas) > 900:
        raise ValueError("Formato inválido.")
    novas = [tuple(int(max(-4000, min(8000, v))) for v in f) for f in faixas]
    if any(len(f) != 4 for f in novas):
        raise ValueError("Formato inválido.")
    with _trava:
        _soltos = sorted((f for f in novas if f[2] > 0 and f[3] > 0), key=lambda f: (f[1], f[0]))
        _trava.notify()


def _mola(p):
    return 1.0 if p >= 1 else 1 - math.exp(-6.2 * p) * math.cos(5.2 * p) * (1 - p)


def _recuos(r):
    """Para cada linha do canto, quantos pixels ficam de fora por não estarem inteiros dentro da curva."""
    return [math.ceil(r - math.sqrt(r * r - (r - i) ** 2) - 1e-9) for i in range(r)]


def _medidas(cartao):
    x, y, l, a, r = map(round, cartao[:5])
    return x, y, l, a, max(0, min(r, a // 2, l // 2))


def _regiao(faixas, dx, dy):
    """Região do Windows a partir de retângulos."""
    dados = (wintypes.DWORD * (8 + 4 * len(faixas)))(32, 1, len(faixas), 16 * len(faixas))
    limites = min(f[0] for f in faixas), min(f[1] for f in faixas), max(f[2] for f in faixas), max(f[3] for f in faixas)
    ctypes.memmove(ctypes.byref(dados, 16), (wintypes.LONG * 4)(*[v + d for v, d in zip(limites, (dx, dy, dx, dy))]), 16)
    ctypes.memmove(ctypes.byref(dados, 32), (wintypes.LONG * (4 * len(faixas)))(*[v + d for f in faixas for v, d in zip(f, (dx, dy, dx, dy))]), 16 * len(faixas))
    return g.ExtCreateRegion(None, ctypes.sizeof(dados), dados)


def _somar(total, parte):
    g.CombineRgn(total, total, parte, 2)
    g.DeleteObject(parte)


def _recortar(cartoes, soltos=()):
    """Mostra só os pixels inteiros de cada cartão; os da beirada da curva ficam com os cantos suaves."""
    dx, dy = _deslocamento
    total = g.CreateRoundRectRgn(0, 0, 0, 0, 0, 0)
    for cartao in cartoes:
        x, y, l, a, r = _medidas(cartao)
        if l < 2 or a < 2:
            continue
        faixas = [(x, y + r, x + l, y + a - r)] if a > 2 * r else []
        for i, fora in enumerate(_recuos(r)):
            if l > 2 * fora:
                faixas = [(x + fora, y + i, x + l - fora, y + i + 1), *faixas, (x + fora, y + a - i - 1, x + l - fora, y + a - i)]
        faixas.sort(key=lambda f: f[1])
        _somar(total, _regiao(faixas, dx, dy))
    for f in soltos:
        _somar(total, g.CreateRectRgn(f[0] + dx, f[1] + dy, f[0] + f[2] + dx, f[1] + f[3] + dy))
    u.SetWindowRgn(_hwnd, total, True)  # o Windows passa a ser dono do recorte


# ---------- cantos suaves ----------
# O recorte do Windows não tem meio-tom. Quatro janelinhas transparentes por cartão, que não recebem
# cliques, desenham só os pixels parciais da curva.

_janelinhas, _desenhos = [], {}


def _cobertura(r):
    """Transparência (0 a 255) dos pixels parciais do canto superior esquerdo."""
    n, saida = 8, {}
    for y, fora in enumerate(_recuos(r)):
        for x in range(fora - 1, -1, -1):
            dentro = sum((r - x - (i + .5) / n) ** 2 + (r - y - (j + .5) / n) ** 2 <= r * r for i in range(n) for j in range(n))
            if not dentro:
                break
            saida[x, y] = round(dentro * 255 / n ** 2)
    return saida


def _desenho(r, cor, canto):
    """Imagem do canto (0 a 3, no sentido horário a partir do superior esquerdo), pronta para o Windows."""
    if (r, cor, canto) not in _desenhos:
        pixels = bytearray(4 * r * r)
        vermelho, verde, azul = bytes.fromhex(cor)
        for (x, y), alfa in _cobertura(r).items():
            x, y = r - 1 - x if canto in (1, 2) else x, r - 1 - y if canto in (2, 3) else y
            p = 4 * (y * r + x)
            pixels[p:p + 4] = bytes((azul * alfa // 255, verde * alfa // 255, vermelho * alfa // 255, alfa))
        cabecalho = (ctypes.c_uint32 * 10)(40, r, -r & 0xFFFFFFFF, 1 | 32 << 16)
        memoria = ctypes.c_void_p()
        contexto = g.CreateCompatibleDC(None)
        imagem = g.CreateDIBSection(contexto, cabecalho, 0, ctypes.byref(memoria), None, 0)
        ctypes.memmove(memoria, bytes(pixels), len(pixels))
        g.SelectObject(contexto, imagem)
        _desenhos[r, cor, canto] = contexto
    return _desenhos[r, cor, canto]


def _esconder_cantos():
    for h in _janelinhas:
        u.ShowWindow(h, 0)


def _suavizar(cartoes, cores):
    pagina = _retangulo(_hwnd)
    x0, y0 = pagina.left + _deslocamento[0], pagina.top + _deslocamento[1]
    n = 0
    for cartao, cor in zip(cartoes, cores):
        x, y, l, a, r = _medidas(cartao)
        if l < 2 or a < 2 or not r:
            continue
        for canto, (cx, cy) in enumerate(((x, y), (x + l - r, y), (x + l - r, y + a - r), (x, y + a - r))):
            if cx + r > u.GetSystemMetrics(0):  # encostado na beira da tela
                continue
            if n == len(_janelinhas):
                # transparente a cliques, sem barra de tarefas, sem roubar o foco, sempre por cima
                _janelinhas.append(u.CreateWindowExW(0x080800A8, "Static", None, 0x80000000, 0, 0, 1, 1, None, None, None, None))
            h = _janelinhas[n]
            u.UpdateLayeredWindow(h, None, ctypes.byref(wintypes.POINT(x0 + cx, y0 + cy)), ctypes.byref(wintypes.SIZE(r, r)),
                                  _desenho(r, cor[canto], canto), ctypes.byref(wintypes.POINT(0, 0)), 0,
                                  ctypes.byref(ctypes.c_uint32(0x01FF0000)), 2)
            u.ShowWindow(h, 4)
            u.SetWindowPos(h, _NO_TOPO, 0, 0, 0, 0, 0x13)
            n += 1
    for h in _janelinhas[n:]:
        u.ShowWindow(h, 0)


def _atender_janelinhas():
    msg = wintypes.MSG()
    while u.PeekMessageW(ctypes.byref(msg), None, 0, 0, 1):
        u.DispatchMessageW(ctypes.byref(msg))


def animar_sempre():
    global _atual, _soltos_feitos
    suave = None
    while True:
        with _trava:
            while not (viva() and (_alvo != _atual or _soltos != _soltos_feitos)):
                if viva():
                    _sem_fundo(_hwnd)  # o Edge pode religar ao mudar de tema ou de foco
                    if suave != (_atual, _cores):
                        suave = (_atual, _cores)
                        _suavizar(_atual, _cores)
                elif suave:
                    suave = None
                    _esconder_cantos()
                _atender_janelinhas()
                _trava.wait(1)
            parado = _alvo == _atual
            if suave and not parado:
                suave = None
                _esconder_cantos()  # durante o movimento a beirada não chama atenção
            p = _mola((time.perf_counter() - _inicio) / DURACAO)
            _atual = _alvo if p == 1 or parado else [[a + (b - a) * p for a, b in zip(o, c)] for o, c in zip(_origem, _alvo)]
            _soltos_feitos = _soltos
            _recortar(_atual, _soltos)
        time.sleep(1 / 90)
