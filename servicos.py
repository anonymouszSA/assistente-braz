"""Cartões da ilha: clima, notícias, música, volume e copiados. Tudo sem chave e sem custo."""
import asyncio
import base64
import ctypes
import gzip
import html
import json
import logging
import re
import threading
import time
import urllib.request
import webbrowser
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from ctypes import wintypes
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import quote_plus, unquote, urlencode, urlparse

import dados

NAVEGADOR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

# ---------- eventos para a ilha ----------

_eventos, _ultimo = [], 0
_ha_evento = threading.Condition()


def publicar(tipo, **campos):
    global _ultimo
    with _ha_evento:
        _ultimo += 1
        _eventos.append({"n": _ultimo, "tipo": tipo, **campos})
        del _eventos[:-60]
        _ha_evento.notify_all()


def esperar_eventos(desde, espera=20):
    """Segura o pedido até haver novidade. desde < 0 devolve só o número atual."""
    with _ha_evento:
        if desde < 0:
            return {"n": _ultimo, "eventos": []}
        _ha_evento.wait_for(lambda: _ultimo != desde, espera)
        return {"n": _ultimo, "eventos": [e for e in _eventos if e["n"] > desde]}


# ---------- cartão da resposta atual ----------

_local = threading.local()


def novo_pedido():
    _local.cartao = None


def mostrar(tipo, **campos):
    _local.cartao = {"tipo": tipo, **campos}


def cartao():
    return getattr(_local, "cartao", None)


# ---------- internet ----------

def _baixar(url, limite=3_000_000):
    with urllib.request.urlopen(urllib.request.Request(url, headers=NAVEGADOR), timeout=12) as r:
        bruto = r.read(limite)
    return gzip.decompress(bruto) if bruto[:2] == b"\x1f\x8b" else bruto  # o g1 às vezes compacta sem ser pedido


def _json(url, **parametros):
    return json.loads(_baixar(f"{url}?{urlencode(parametros)}"))


# ---------- clima (open-meteo.com) ----------

UFS = {"Acre": 12, "Alagoas": 27, "Amapá": 16, "Amazonas": 13, "Bahia": 29, "Ceará": 23, "Distrito Federal": 53,
       "Espírito Santo": 32, "Goiás": 52, "Maranhão": 21, "Mato Grosso": 51, "Mato Grosso do Sul": 50, "Minas Gerais": 31,
       "Pará": 15, "Paraíba": 25, "Paraná": 41, "Pernambuco": 26, "Piauí": 22, "Rio de Janeiro": 33,
       "Rio Grande do Norte": 24, "Rio Grande do Sul": 43, "Rondônia": 11, "Roraima": 14, "Santa Catarina": 42,
       "São Paulo": 35, "Sergipe": 28, "Tocantins": 17}


def ceu(codigo):
    """(descrição, ícone) do código meteorológico WMO."""
    for limite, nome, icone in ((0, "Céu limpo", "sol"), (1, "Quase limpo", "sol"), (2, "Parcialmente nublado", "parcial"),
                                (3, "Nublado", "nuvem"), (48, "Neblina", "nevoa"), (57, "Garoa", "chuva"), (67, "Chuva", "chuva"),
                                (77, "Neve", "neve"), (82, "Pancadas de chuva", "chuva"), (86, "Neve", "neve"),
                                (99, "Trovoadas", "raio")):
        if codigo <= limite:
            return nome, icone
    return "Tempo instável", "nuvem"


def achar_cidade(nome):
    for extra in ({"countryCode": "BR"}, {}):
        achados = _json("https://geocoding-api.open-meteo.com/v1/search", name=nome, count=1, language="pt", **extra).get("results")
        if achados:
            c = achados[0]
            return {"nome": c["name"], "estado": c.get("admin1") or c.get("country", ""), "lat": c["latitude"], "lon": c["longitude"]}
    return None


def clima(cidade=None, amanha=False):
    """Previsão da cidade pedida ou da salva. A primeira cidade pedida vira a padrão."""
    salva = dados.ler("config").get("cidade")
    local = achar_cidade(cidade) if cidade else salva
    if cidade and not local:
        raise ValueError(f"Não encontrei a cidade {cidade}.")
    if not local:
        return None
    if not salva:
        dados.salvar_config({"cidade": local})
    p = _json("https://api.open-meteo.com/v1/forecast", latitude=local["lat"], longitude=local["lon"], timezone="auto", forecast_days=2,
              current="temperature_2m,apparent_temperature,weather_code,is_day",
              hourly="temperature_2m,precipitation_probability,weather_code",
              daily="temperature_2m_max,temperature_2m_min,precipitation_probability_max,apparent_temperature_max,weather_code")
    agora, h, d = p["current"], p["hourly"], p["daily"]
    comeco = next(i for i, t in enumerate(h["time"]) if t > agora["time"])
    descricao, icone = ceu(d["weather_code"][1] if amanha else agora["weather_code"])
    dia = int(amanha)
    horas = [24 + x for x in (7, 10, 13, 16, 20)] if amanha else range(comeco, comeco + 5)
    return {
        "amanha": amanha,
        "cidade": local["nome"], "estado": local["estado"], "uf": UFS.get(local["estado"]), "lat": local["lat"], "lon": local["lon"],
        "graus": round(d["temperature_2m_max"][1] if amanha else agora["temperature_2m"]),
        "sensacao": round(d["apparent_temperature_max"][1] if amanha else agora["apparent_temperature"]),
        "ceu": descricao, "icone": icone, 
        "max": round(d["temperature_2m_max"][dia]), "min": round(d["temperature_2m_min"][dia]),
        "chuva": d["precipitation_probability_max"][dia] or 0,
        "horas": [{"hora": f"{int(h['time'][i][11:13])}h", "graus": round(h["temperature_2m"][i]),
                   "chuva": h["precipitation_probability"][i] or 0, "icone": ceu(h["weather_code"][i])[1]}
                  for i in horas],
    }


def falar_clima(c):
    chuva = f"Chance de chuva de {c['chuva']}%." if c["chuva"] >= 20 else "Pouca chance de chuva."
    if c["amanha"]:
        return f"Amanhã em {c['cidade']}: {c['ceu'].lower()}, com máxima de {c['max']} e mínima de {c['min']}. {chuva}"
    return (f"Em {c['cidade']} faz {c['graus']} graus, {c['ceu'].lower()}, com sensação de {c['sensacao']}. "
            f"Máxima de {c['max']} e mínima de {c['min']}. {chuva}")


# ---------- notícias (RSS público do g1) ----------

EDITORIAS = ("", "politica/", "economia/", "mundo/", "tecnologia/")  # "" são as principais
_RSS = "https://g1.globo.com/rss/g1/"
_noticias = (0.0, [])


def _do_g1(url):
    p = urlparse(url)
    return p.scheme == "https" and p.hostname and p.hostname.endswith((".globo.com", ".glbimg.com"))


def ler_rss(xml, agora=None):
    if b"<!ENTITY" in xml:
        raise ValueError("RSS inválido.")
    limite = (agora or datetime.now(timezone.utc)) - timedelta(hours=48)  # alguns canais do g1 estão parados há anos
    saida = []
    for i in ET.fromstring(xml).iter("item"):
        titulo, link = (i.findtext("title") or "").strip(), (i.findtext("link") or "").strip()
        if not titulo or not _do_g1(link) or "publicitario" in link:
            continue
        try:
            publicada = parsedate_to_datetime(i.findtext("pubDate") or "")
            if publicada.replace(tzinfo=publicada.tzinfo or timezone.utc) < limite:
                continue
        except (ValueError, TypeError):
            continue
        resumo = i.findtext("{http://www.w3.org/2005/Atom}subtitle") or ""
        if not resumo.strip():
            resumo = re.sub(r"<[^>]+>", " ", i.findtext("description") or "")
        resumo = re.sub(r"\s+", " ", html.unescape(resumo)).strip()
        midia = i.find("{http://search.yahoo.com/mrss/}content")
        foto = midia.get("url", "") if midia is not None else ""
        saida.append({"titulo": titulo, "resumo": resumo[:260], "link": link, "foto": foto if _do_g1(foto) else ""})
    return saida


TEMAS = {"tecnologia": "tecnologia/", "economia": "economia/", "politica": "politica/", "mundo": "mundo/", "educacao": "educacao/",
         "saude": "ciencia-e-saude/", "ciencia": "ciencia-e-saude/", "carros": "carros/", "cultura": "pop-arte/", "famosos": "pop-arte/", "musica": "pop-arte/"}


def noticias(tema=None):
    """A notícia mais recente de cada editoria, ou cinco de um tema. As principais valem por 10 minutos."""
    global _noticias
    if tema:
        lista = ler_rss(_baixar(f"{_RSS}{TEMAS[tema]}"))[:5]
        if not lista:
            raise ValueError(f"O g1 não tem notícias novas de {tema} agora.")
        return lista
    if time.time() - _noticias[0] < 600:
        return _noticias[1]

    def editoria(nome):
        try:
            return ler_rss(_baixar(f"{_RSS}{nome}"))
        except (OSError, ET.ParseError, ValueError):
            return []

    with ThreadPoolExecutor(5) as grupo:
        listas = list(grupo.map(editoria, EDITORIAS))
    escolhidas, vistos = [], set()
    for lista in listas:
        n = next((n for n in lista if n["link"] not in vistos), None)
        if n:
            vistos.add(n["link"])
            escolhidas.append(n)
    if not escolhidas:
        raise ValueError("Não consegui buscar as notícias agora. Confira a internet.")
    _noticias = (time.time(), escolhidas)
    return escolhidas


def abrir_noticia(link):
    if not _do_g1(link):
        raise ValueError("Endereço inválido.")
    webbrowser.open(link)


# ---------- música ----------

musica = None  # o que está tocando agora em qualquer programa


def procurar_musica(nome):
    """Primeiro vídeo do YouTube para o nome, por busca direta. None se não achar."""
    try:
        pagina = unquote(_baixar(f"https://duckduckgo.com/?q={quote_plus(chr(92) + nome + ' site:youtube.com/watch')}", 200_000).decode("utf-8", "replace"))
    except OSError:
        return None
    m = re.search(r"youtube\.com/watch(?:\?v=|/)([\w-]{11})(?![\w-])", pagina)
    if not m:
        return None
    link = f"https://www.youtube.com/watch?v={m[1]}"
    try:
        d = json.loads(_baixar(f"https://www.youtube.com/oembed?format=json&url={quote_plus(link)}"))
    except (OSError, ValueError):
        return None
    return {"titulo": d["title"], "artista": d["author_name"].removesuffix(" - Topic"), "capa": f"https://i.ytimg.com/vi/{m[1]}/mqdefault.jpg", "link": link}


def tocar(nome):
    m = procurar_musica(nome)
    if not m:
        webbrowser.open("https://www.youtube.com/results?search_query=" + quote_plus(nome))
        return f"Não achei {nome} direto. Abri a busca no YouTube para você escolher."
    webbrowser.open(m["link"])
    mostrar("musica", musica={**m, "tocando": True, "posicao": 0, "duracao": 0})
    return f"Tocando {m['titulo']}."


async def _ler_midia(gerente, anterior):
    from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionPlaybackStatus as Situacao
    from winrt.windows.storage.streams import Buffer, DataReader, InputStreamOptions

    s = gerente.get_current_session()
    if not s:
        return None
    p = await s.try_get_media_properties_async()
    if not p or not p.title:
        return None
    tempo = s.get_timeline_properties()
    tocando = s.get_playback_info().playback_status == Situacao.PLAYING
    posicao, duracao = tempo.position.total_seconds(), tempo.end_time.total_seconds()
    if tocando and duracao:
        passou = (datetime.now(timezone.utc) - tempo.last_updated_time).total_seconds()
        posicao = min(duracao, posicao + max(0, passou if passou < 86400 else 0))
    if anterior and (anterior["titulo"], anterior["artista"]) == (p.title, p.artist) and anterior["capa"]:
        capa = anterior["capa"]
    else:
        capa = ""
        if p.thumbnail:
            fluxo = await p.thumbnail.open_read_async()
            if 0 < fluxo.size < 3_000_000:
                b = Buffer(fluxo.size)
                await fluxo.read_async(b, fluxo.size, InputStreamOptions.READ_AHEAD)
                bruto = bytearray(b.length)
                DataReader.from_buffer(b).read_bytes(bruto)
                tipo = "image/png" if bruto[:4] == b"\x89PNG" else "image/jpeg"
                capa = f"data:{tipo};base64,{base64.b64encode(bruto).decode()}"
    return {"titulo": p.title, "artista": p.artist or "", "capa": capa, "tocando": tocando,
            "posicao": round(posicao, 1), "duracao": round(duracao, 1)}


def vigiar_musica():
    async def laco():
        global musica
        from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as Gerente

        gerente, falhas = await Gerente.request_async(), 0
        while True:
            try:
                nova = await _ler_midia(gerente, musica)
                falhas = 0
            except OSError:  # o programa fechou no meio da leitura
                nova, falhas = musica, falhas + 1
                if falhas > 5:
                    nova = None
            chave = lambda m: m and (m["titulo"], m["artista"], m["tocando"], bool(m["capa"]), m["duracao"] > 0)
            pulou = bool(nova and musica and abs(nova["posicao"] - musica["posicao"]) > 5)
            mudou = chave(nova) != chave(musica) or pulou
            musica = nova
            if mudou:
                publicar("musica", musica=nova)
            await asyncio.sleep(1)

    try:
        asyncio.run(laco())
    except Exception:
        logging.exception("musica")


# ---------- volume ----------

def _alto_falante():
    import comtypes
    from pycaw.pycaw import AudioUtilities

    comtypes.CoInitialize()
    return AudioUtilities.GetSpeakers().EndpointVolume


def ler_volume():
    """Porcentagem do volume, 0 se mudo, None sem saída de som."""
    try:
        v = _alto_falante()
        return 0 if v.GetMute() else round(v.GetMasterVolumeLevelScalar() * 100)
    except Exception:
        return None


def mudo(ligar):
    _alto_falante().SetMute(1 if ligar else 0, None)


def definir_volume(valor):
    v = _alto_falante()
    v.SetMute(0, None)
    v.SetMasterVolumeLevelScalar(max(0, min(100, int(valor))) / 100, None)


# ---------- copiados (só na memória, some ao encerrar) ----------

copiados = []


def _texto_copiado():
    u, k = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
    u.GetClipboardData.restype = k.GlobalLock.restype = ctypes.c_void_p
    k.GlobalLock.argtypes = k.GlobalUnlock.argtypes = [ctypes.c_void_p]
    k.GlobalSize.argtypes, k.GlobalSize.restype = [ctypes.c_void_p], ctypes.c_size_t
    # Gerenciadores de senha marcam o que não deve ser guardado.
    for formato in ("ExcludeClipboardContentFromMonitorProcessing", "Clipboard Viewer Ignore", "CanIncludeInClipboardHistory"):
        if u.IsClipboardFormatAvailable(u.RegisterClipboardFormatW(formato)):
            return None
    if not u.IsClipboardFormatAvailable(13) or not u.OpenClipboard(None):
        return None
    try:
        h = u.GetClipboardData(13)
        p = k.GlobalLock(h) if h else None
        if not p:
            return None
        try:
            return ctypes.string_at(p, min(k.GlobalSize(h), 40_000)).decode("utf-16-le", "replace").split("\0")[0]
        finally:
            k.GlobalUnlock(h)
    finally:
        u.CloseClipboard()


def vigiar_copiados():
    numero = ctypes.windll.user32.GetClipboardSequenceNumber
    visto = numero()
    while True:
        time.sleep(0.6)
        atual = numero()
        if atual == visto:
            continue
        visto = atual
        try:
            if not dados.ler("config").get("copiados"):
                copiados.clear()
                continue
            texto = (_texto_copiado() or "").strip()
            if texto:
                copiados[:] = [{"id": dados.novo_id(), "texto": texto, "quando": f"{datetime.now():%H:%M}"}] + [c for c in copiados if c["texto"] != texto][:29]
                publicar("copiados")
        except Exception:
            logging.exception("copiados")


# ---------- atalho de teclado ----------

def vigiar_atalho():
    """Ctrl+Alt+B chama o Braz de qualquer programa."""
    u = ctypes.WinDLL("user32")
    if not u.RegisterHotKey(None, 1, 0x4000 | 0x0002 | 0x0001, 0x42):
        return
    msg = wintypes.MSG()
    while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == 0x0312:
            publicar("chamar")
