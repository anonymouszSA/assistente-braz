"""WhatsApp pelas notificações, Telegram, casa inteligente, Notion, GitHub, Zapier, imagens, vídeos e tranca."""
import asyncio
import base64
import hashlib
import hmac
import io
import json
import logging
import os
import re
import secrets
import shutil
import sys
import threading
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from urllib.parse import quote, urlencode, urlparse

import dados
import extras
import servicos

TESTE = "BRAZ_DADOS" in os.environ


# ---------- pedidos à internet ----------

class _SemDesvio(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *_):
        return None  # um desvio levaria a chave da pessoa para outro site


_abridor = urllib.request.build_opener(_SemDesvio)


def _api(url, corpo=None, metodo=None, chave=None, espera=15, **cabecalhos):
    cab = {"User-Agent": "assistente-braz", "Accept": "application/json", **{k.replace("_", "-"): v for k, v in cabecalhos.items()}}
    if chave:
        cab["Authorization"] = "Bearer " + chave
    if corpo is not None:
        cab["Content-Type"] = "application/json"
        corpo = json.dumps(corpo).encode()
    with _abridor.open(urllib.request.Request(url, corpo, cab, method=metodo), timeout=espera) as r:
        bruto = r.read(5_000_000)
    return json.loads(bruto) if bruto.strip() else {}


def _tentar(nome, f):
    """Troca erros técnicos por frases claras."""
    try:
        return f()
    except urllib.error.HTTPError as e:
        motivo = {401: "não aceitou a chave", 403: "não deu permissão para isso", 404: "não encontrou o que pedi", 429: "pediu para esperar um pouco"}.get(e.code, f"respondeu com o erro {e.code}")
        raise ValueError(f"{nome} {motivo}.") from None
    except (OSError, ValueError) as e:
        if isinstance(e, ValueError) and not isinstance(e, json.JSONDecodeError):
            raise
        raise ValueError(f"Não consegui falar com {nome}. Confira o endereço e a internet.") from None


# ---------- contas conectadas ----------

NOMES = {"casa": "A casa inteligente", "notion": "O Notion", "github": "O GitHub", "zapier": "O Zapier", "telegram": "O Telegram"}


def conta(servico):
    c = dados.ler("conexoes").get(servico)
    return dados.abrir_segredo(c["segredo"]) if c else None


def _exigir(servico):
    c = conta(servico)
    if not c:
        raise ValueError(f"{NOMES[servico]} não está conectado. Você pode conectar na página Conexões.")
    return c


def ligadas():
    return {k: v["mostra"] for k, v in dados.ler("conexoes").items()}


def sair(servico):
    if servico not in NOMES:
        raise ValueError("Serviço desconhecido.")
    dados.salvar_conexao(servico, None)


def _limpo(corpo, campo, limite=500):
    v = corpo.get(campo)
    if not isinstance(v, str) or not v.strip():
        raise ValueError("Preencha todos os campos.")
    if re.search(r"[\r\n]", v.strip()):
        raise ValueError("Confira o que você colou: veio com quebra de linha.")
    return v.strip()[:limite]


def conectar(servico, corpo):
    if servico == "casa":
        url, chave = _limpo(corpo, "endereco").rstrip("/"), _limpo(corpo, "chave")
        url = url if "://" in url else "http://" + url
        p = urlparse(url)
        if p.scheme not in ("http", "https") or not p.hostname or p.username:
            raise ValueError("Endereço inválido. Exemplo: http://homeassistant.local:8123")
        _tentar(NOMES[servico], lambda: _api(url + "/api/", chave=chave))
        dados.salvar_conexao("casa", {"url": url, "chave": chave}, p.hostname)
    elif servico == "github":
        chave = _limpo(corpo, "chave")
        quem = _tentar(NOMES[servico], lambda: _api("https://api.github.com/user", chave=chave))["login"]
        dados.salvar_conexao("github", {"chave": chave}, quem)
    elif servico == "notion":
        chave = _limpo(corpo, "chave")
        ids = re.findall(r"[0-9a-f]{32}", urlparse(_limpo(corpo, "endereco")).path.replace("-", ""))
        if not ids:
            raise ValueError("Cole o link da página do Notion onde o Braz vai anotar.")
        pagina = _tentar(NOMES[servico], lambda: _notion(f"pages/{ids[-1]}", chave=chave))
        dados.salvar_conexao("notion", {"chave": chave, "pagina": ids[-1]}, _titulo_notion(pagina))
    elif servico == "zapier":
        nome, url = _limpo(corpo, "nome", 60), _limpo(corpo, "endereco")
        if not url.startswith("https://hooks.zapier.com/"):
            raise ValueError("O link do Zapier começa com https://hooks.zapier.com/")
        zaps = {k: v for k, v in (conta("zapier") or {}).items() if _igual(k) != _igual(nome)}
        zaps[nome] = url
        dados.salvar_conexao("zapier", zaps, ", ".join(zaps))
    elif servico == "telegram":
        chave = _limpo(corpo, "chave")
        if not re.fullmatch(r"\d{5,15}:[\w-]{30,60}", chave):
            raise ValueError("Essa chave não parece ser de um bot do Telegram.")
        bot = _tentar(NOMES[servico], lambda: _telegram(chave, "getMe"))["username"]
        novo_codigo()
        dados.salvar_conexao("telegram", {"chave": chave, "dono": None}, "@" + bot)
    else:
        raise ValueError("Serviço desconhecido.")


def _igual(t):
    from acoes import sem_acento

    return sem_acento(t).strip()


# ---------- casa inteligente (Home Assistant) ----------

def casa(pedido):
    c = _exigir("casa")
    r = _tentar(NOMES["casa"], lambda: _api(c["url"] + "/api/conversation/process", {"text": pedido, "language": "pt-BR"}, chave=c["chave"]))
    try:
        return r["response"]["speech"]["plain"]["speech"] or "Feito."
    except (KeyError, TypeError):
        return "A casa recebeu o pedido, mas não disse o que fez."


# ---------- Notion ----------

def _notion(rota, corpo=None, metodo=None, chave=None):
    return _api("https://api.notion.com/v1/" + rota, corpo, metodo, chave, Notion_Version="2022-06-28")


def _titulo_notion(pagina):
    for p in pagina.get("properties", {}).values():
        if p.get("type") == "title":
            return "".join(t.get("plain_text", "") for t in p["title"]) or "página sem título"
    return "página sem título"


def notion_anotar(texto):
    c = _exigir("notion")
    bloco = {"object": "block", "type": "bulleted_list_item", "bulleted_list_item": {"rich_text": [{"type": "text", "text": {"content": texto[:1900]}}]}}
    _tentar(NOMES["notion"], lambda: _notion(f"blocks/{c['pagina']}/children", {"children": [bloco]}, "PATCH", c["chave"]))
    return "Anotado no Notion."


def notion_procurar(termo):
    c = _exigir("notion")
    r = _tentar(NOMES["notion"], lambda: _notion("search", {"query": termo, "page_size": 8, "filter": {"property": "object", "value": "page"}}, chave=c["chave"]))
    return [{"titulo": _titulo_notion(p), "link": p.get("url", "")} for p in r.get("results", [])]


# ---------- GitHub ----------

def github_novidades():
    c = _exigir("github")
    lista = _tentar(NOMES["github"], lambda: _api("https://api.github.com/issues?filter=assigned&state=open&per_page=10", chave=c["chave"]))
    return [{"titulo": i["title"], "repositorio": i.get("repository", {}).get("full_name", ""), "tipo": "pull request" if "pull_request" in i else "issue"} for i in lista]


def falar_github():
    r = github_novidades()
    if not r:
        return "Você não tem nada aberto no seu nome no GitHub."
    return f"Você tem {len(r)} {'item aberto' if len(r) == 1 else 'itens abertos'} no GitHub: " + "; ".join(f"{i['titulo']}, em {i['repositorio']}" for i in r[:3]) + "."


def github_criar(repositorio, titulo, texto):
    c = _exigir("github")
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repositorio) or ".." in repositorio:
        raise ValueError("Diga o repositório no formato dono/nome.")
    r = _tentar(NOMES["github"], lambda: _api(f"https://api.github.com/repos/{repositorio}/issues", {"title": titulo[:200], "body": texto}, chave=c["chave"]))
    return f"Issue {r['number']} criada em {repositorio}."


# ---------- Zapier ----------

def zapier(nome, texto=""):
    zaps = _exigir("zapier")
    achado = next((k for k in zaps if _igual(k) == _igual(nome)), None)
    if not achado:
        raise ValueError(f"Não conheço esse zap. Os que tenho são: {', '.join(zaps)}.")
    _tentar(NOMES["zapier"], lambda: _api(zaps[achado], {"origem": "Assistente Braz", "zap": achado, "texto": texto, "quando": datetime.now().isoformat(timespec="seconds")}))
    return f"Zap {achado} disparado."


# ---------- Telegram: o Braz no celular ----------

_codigo, _erros = "", 0


def novo_codigo():
    global _codigo, _erros
    _codigo, _erros = f"{secrets.randbelow(10**6):06}", 0


def codigo_do_telegram():
    """O código aparece só no painel, enquanto nenhum celular foi ligado."""
    c = conta("telegram")
    if not c or c["dono"]:
        return ""
    if not _codigo:
        novo_codigo()
    return _codigo


def _telegram(chave, metodo, espera=15, **corpo):
    return _api(f"https://api.telegram.org/bot{chave}/{metodo}", corpo, espera=espera)["result"]


def avisar_celular(texto):
    c = conta("telegram")
    if c and c["dono"]:
        threading.Thread(target=_mandar, args=(c, c["dono"], texto), daemon=True).start()


def _mandar(c, para, texto):
    try:
        _telegram(c["chave"], "sendMessage", chat_id=para, text=texto[:4000])
    except (OSError, ValueError) as e:
        logging.error("telegram: %s", type(e).__name__)  # o endereço tem a chave: nunca vai para o registro


def receber_telegram(c, m, responder, agora=None):
    """Trata uma mensagem. Só o celular pareado é atendido."""
    global _erros
    chat, texto = m.get("chat", {}), (m.get("text") or "").strip()
    quem = m.get("from", {}).get("id")
    if chat.get("type") != "private" or not quem:
        return
    if not c["dono"]:
        if hmac.compare_digest(texto.encode(), codigo_do_telegram().encode()):
            dados.salvar_conexao("telegram", {**c, "dono": quem}, ligadas()["telegram"])
            novo_codigo()
            servicos.publicar("mudou")
            return _mandar(c, quem, "Pronto, este celular está ligado ao seu Braz. Pode pedir por texto ou pelo microfone do teclado.")
        _erros += 1
        if _erros >= 5:
            novo_codigo()
            servicos.publicar("mudou")
        return _mandar(c, quem, "Mande o código de 6 números que aparece no Braz, na página Conexões.")
    if quem != c["dono"]:
        return
    if (agora or time.time()) - m.get("date", 0) > 120:
        return _mandar(c, quem, "O PC estava desligado quando você mandou isso, então não fiz. Mande de novo se ainda quiser.")
    if not texto:
        return _mandar(c, quem, "Por aqui eu entendo só texto. Para falar, use o microfone do teclado.")
    if texto == "/start":
        return _mandar(c, quem, "Oi! O que você precisa?")
    _mandar(c, quem, responder(texto))


def vigiar_telegram(responder):
    proxima = 0
    while True:
        try:
            c = conta("telegram")
            if not c:
                proxima = 0
                time.sleep(3)
                continue
            for u in _telegram(c["chave"], "getUpdates", espera=35, offset=proxima, timeout=25, allowed_updates=["message"]):
                proxima = u["update_id"] + 1
                if u.get("message"):
                    try:
                        receber_telegram(conta("telegram") or c, u["message"], responder)
                    except Exception as e:
                        logging.error("telegram: %s", type(e).__name__)
        except Exception as e:
            logging.error("telegram: %s", type(e).__name__)
            time.sleep(15)


# ---------- WhatsApp, pelas notificações do Windows ----------

mensagens = []  # só na memória: some ao fechar o Braz
_vistas = set()


def nova_mensagem(de, texto):
    m = {"id": dados.novo_id(), "de": de[:80], "texto": texto[:1000], "hora": f"{datetime.now():%H:%M}"}
    mensagens.insert(0, m)
    del mensagens[40:]
    if trancado():
        servicos.publicar("aviso", motivo="whatsapp", rotulo="WhatsApp", texto="Mensagem nova", hora=m["hora"], fala="Chegou uma mensagem.")
    else:
        servicos.publicar("aviso", motivo="whatsapp", rotulo="WhatsApp", texto=f"{m['de']}: {m['texto'][:140]}", hora=m["hora"], fala=f"Mensagem de {m['de']}.")


def do_whatsapp(aviso):
    """(quem, texto) se a notificação for do WhatsApp."""
    try:
        info = aviso.app_info
        if "whatsapp" not in (info.app_user_model_id + info.display_info.display_name).lower():
            return None
        visual = aviso.notification.visual.get_binding("ToastGeneric")
        partes = [t.text.strip() for t in visual.get_text_elements() if t.text.strip()]
    except (OSError, AttributeError):
        return None
    return (partes[0], " ".join(partes[1:])) if len(partes) > 1 else None


async def _olhar_avisos():
    from winrt.windows.ui.notifications import NotificationKinds
    from winrt.windows.ui.notifications.management import UserNotificationListener

    central, primeira = UserNotificationListener.current, True
    while True:
        if dados.ler("config").get("whatsapp") is not True:
            primeira = True
            mensagens.clear()
            _vistas.clear()
        else:
            atuais = {a.id: a for a in await central.get_notifications_async(NotificationKinds.TOAST)}
            for id_ in sorted(atuais.keys() - _vistas):
                m = None if primeira else do_whatsapp(atuais[id_])
                if m:
                    nova_mensagem(*m)
            _vistas.clear()
            _vistas.update(atuais)
            primeira = False
        await asyncio.sleep(3)


def vigiar_whatsapp():
    while True:
        try:
            asyncio.run(_olhar_avisos())
        except Exception:
            logging.exception("notificações")
            time.sleep(60)


def pode_ler_avisos():
    try:
        from winrt.windows.ui.notifications.management import UserNotificationListener

        return UserNotificationListener.current.get_access_status() == 1
    except (ImportError, OSError):
        return False


def falar_mensagens():
    if dados.ler("config").get("whatsapp") is not True:
        servicos.mostrar("painel", secao="conexoes")
        return "Ligue a leitura do WhatsApp nesta página."
    if not mensagens:
        return "Não chegou nenhuma mensagem desde que o Braz abriu."
    return "\n".join(f"{m['de']}, às {m['hora']}: {m['texto'][:200]}" for m in mensagens[:5])


# ---------- criar imagens (pollinations.ai, sem chave) ----------

def _pasta(nome):
    p = dados.PASTA / nome.lower() if TESTE else Path.home() / nome / "Braz"
    p.mkdir(parents=True, exist_ok=True)
    return p


def criar_imagem(descricao):
    from PIL import Image

    descricao = descricao.strip()[:600]
    url = "https://image.pollinations.ai/prompt/" + quote(descricao, safe="") + "?" + urlencode({"width": 1024, "height": 1024, "nologo": "true", "private": "true", "safe": "true", "seed": secrets.randbelow(10**6)})
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=servicos.NAVEGADOR), timeout=100) as r:
            bruto = r.read(20_000_000)
        figura = Image.open(io.BytesIO(bruto))
        figura.load()
    except Exception as e:
        logging.error("imagem: %s", e)
        raise ValueError("O serviço de imagens não respondeu agora. Tente de novo daqui a pouco.") from None
    figura = figura.convert("RGB")
    arq = extras._livre(_pasta("Pictures"), extras.nome_limpo(descricao[:50], "imagem") + ".jpg")
    figura.save(arq, quality=94)
    extras.achados[:] = [str(arq)]
    figura.thumbnail((480, 480))
    mini = io.BytesIO()
    figura.save(mini, "JPEG", quality=85)
    servicos.mostrar("imagem", src="data:image/jpeg;base64," + base64.b64encode(mini.getvalue()).decode(), nome=arq.name)
    return "A imagem está pronta. Salvei em Imagens, na pasta Braz."


# ---------- baixar vídeos ----------

_baixando = threading.Lock()


def baixar_video(url, so_audio=False):
    p = urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Preciso do link do vídeo, começando com https.")
    if not _baixando.acquire(blocking=False):
        return "Já estou baixando um vídeo. Espere ele terminar."
    threading.Thread(target=_baixar, args=(url, so_audio), daemon=True).start()
    return f"Estou baixando {'o áudio' if so_audio else 'o vídeo'}. Aviso quando terminar."


def _baixar(url, so_audio):
    try:
        texto = f"Vídeo salvo: {baixar_agora(url, so_audio).name}"
    except Exception as e:
        t = str(e).lower()
        logging.error("vídeo: %s", re.sub(r"https?://\S+", "<link>", str(e))[:300])
        texto = "Não consegui baixar: " + ("o site pede que você esteja com a conta aberta." if re.search(r"log ?in|sign in|cookies|private|rate-limit", t)
                                          else "esse site não é aceito." if "unsupported url" in t else "o disco está quase cheio." if "disco" in t else "o vídeo não está disponível ou o site bloqueou.")
    finally:
        _baixando.release()
    servicos.publicar("aviso", motivo="video", rotulo="Vídeo", texto=texto, hora=f"{datetime.now():%H:%M}", fala=texto.split(":")[0] + ".")


DENO = {"url": "https://github.com/denoland/deno/releases/download/v2.9.10/deno-x86_64-pc-windows-msvc.zip",
        "soma": "428008ea031e5de664a50d321e1f628bde45d6d40d333e861868b1af412340b2"}


def _deno():
    """O YouTube exige este programa. Pesa 97 MB, então só é baixado no primeiro vídeo."""
    ja = shutil.which("deno") or next((str(p) for p in (Path(sys.executable).with_name("deno.exe"), dados.PASTA.parent / "programas" / "deno.exe") if p.exists()), "")
    if ja:
        return ja
    destino = dados.PASTA.parent / "programas" / "deno.exe"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(DENO["url"], timeout=60) as r:
        conteudo = zipfile.ZipFile(io.BytesIO(r.read())).read("deno.exe")
    if hashlib.sha256(conteudo).hexdigest() != DENO["soma"]:
        raise ValueError("o componente de vídeo veio danificado")
    tmp = destino.with_suffix(".tmp")
    tmp.write_bytes(conteudo)
    os.replace(tmp, destino)
    return str(destino)


def baixar_agora(url, so_audio=False):
    import yt_dlp

    pasta = _pasta("Videos")
    if shutil.disk_usage(pasta).free < 3 * 1024**3:
        raise OSError("disco quase cheio")
    junta = shutil.which("ffmpeg")
    opcoes = {"noplaylist": True, "quiet": True, "no_warnings": True, "noprogress": True, "windowsfilenames": True, "max_filesize": 2 * 1024**3,
              "outtmpl": str(pasta / "%(title).80s [%(id).20s].%(ext)s"), "socket_timeout": 20, "retries": 3, "enable_file_urls": False,
              "format": ("ba[ext=m4a]/ba/b" if so_audio else "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*[height<=1080]+ba/b" if junta else "b[ext=mp4]/b")}
    if re.search(r"//([\w-]+\.)*(youtube\.com|youtu\.be)/", url):
        try:
            opcoes["js_runtimes"] = {"deno": {"path": _deno()}}
        except (OSError, ValueError) as e:
            logging.error("vídeo: componente: %s", e)
    with yt_dlp.YoutubeDL(opcoes) as y:
        info = y.extract_info(url)
        info = info["entries"][0] if info.get("entries") else info
        feitos = info.get("requested_downloads") or []
    if not feitos or not Path(feitos[0]["filepath"]).exists():
        raise ValueError("nada foi baixado")
    arq = Path(feitos[0]["filepath"])
    extras.achados[:] = [str(arq)]
    return arq


# ---------- tranca do Braz ----------

_trancado = False
_falhas, _espere = 0, 0.0
_trava_pin = threading.Lock()


def tem_pin():
    return bool(dados.ler("trava").get("hash"))


def trancado():
    return _trancado


def trancar():
    global _trancado
    if not tem_pin():
        servicos.mostrar("painel", secao="ajustes")
        return "Crie primeiro um PIN em Configurações, em Tranca."
    _trancado = True
    servicos.publicar("mudou")
    return "Tranquei. Para usar de novo, digite o PIN."


def _hash(pin, sal):
    return hashlib.scrypt(pin.encode(), salt=sal, n=2**15, r=8, p=1, maxmem=2**26).hex()


def _confere(pin):
    global _falhas, _espere
    with _trava_pin:
        if time.monotonic() < _espere:
            raise ValueError(f"Muitas tentativas. Espere {int(_espere - time.monotonic()) + 1} segundos.")
        t = dados.ler("trava")
        if isinstance(pin, str) and hmac.compare_digest(_hash(pin[:64], bytes.fromhex(t["sal"])), t["hash"]):
            _falhas = 0
            return
        _falhas += 1
        if _falhas >= 5:
            _espere = time.monotonic() + min(600, 30 * 2 ** (_falhas - 5))
    raise ValueError("PIN errado.")


def definir_pin(novo, atual=None):
    if tem_pin():
        _confere(atual)
    if novo is None:
        return dados._gravar("trava", {})
    if not isinstance(novo, str) or not re.fullmatch(r"\d{4,12}", novo):
        raise ValueError("O PIN precisa ter de 4 a 12 números.")
    sal = secrets.token_bytes(16)
    dados._gravar("trava", {"sal": sal.hex(), "hash": _hash(novo, sal)})


def destrancar(pin=None, hello=False):
    global _trancado
    if hello:
        _verificar_hello()
    else:
        _confere(pin)
    _trancado = False
    servicos.publicar("mudou")


def tem_hello():
    try:
        from winrt.windows.security.credentials.ui import UserConsentVerifier

        return UserConsentVerifier.check_availability_async().get() == 0
    except (ImportError, OSError):
        return False


def _verificar_hello():
    from winrt.windows.security.credentials.ui import UserConsentVerifier

    if not tem_hello() or UserConsentVerifier.request_verification_async("Destrancar o Assistente Braz").get() != 0:
        raise ValueError("O Windows não confirmou que é você.")
