"""Cotações, contas, tradução, arquivos, gaveta, atalhos ensinados, gravações e e-mail (só leitura)."""
import ast
import base64
import email
import email.policy
import imaplib
import json
import operator
import os
import re
import shutil
import subprocess
import sys
import time
import webbrowser
from datetime import datetime
from email.utils import parseaddr
from pathlib import Path
from urllib.parse import urlparse

import acoes
import computador
import dados
import servicos

# ---------- cotações (awesomeapi.com.br) ----------

MOEDAS = {"dolar": ("USD", "Dólar", "💵"), "euro": ("EUR", "Euro", "💶"), "libra": ("GBP", "Libra", "💷"), "bitcoin": ("BTC", "Bitcoin", "🪙"),
          "ethereum": ("ETH", "Ethereum", "🪙"), "peso argentino": ("ARS", "Peso argentino", "💵")}


def reais(v):
    casas = 2 if abs(v) >= 0.1 else 4
    return "R$ " + f"{v:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def cotacao(moeda, quantia=1):
    codigo, nome, icone = MOEDAS[moeda]
    c = servicos._json(f"https://economia.awesomeapi.com.br/json/last/{codigo}-BRL")[codigo + "BRL"]
    valor, muda = float(c["bid"]), float(c["pctChange"])
    lado = "estável" if abs(muda) < 0.05 else f"{'subindo' if muda > 0 else 'caindo'} {abs(muda):.2f}%".replace(".", ",")
    quanto = f"{quantia:g}".replace(".", ",")
    servicos.mostrar("dado", icone=icone, rotulo=nome if quantia == 1 else f"{quanto} × {nome}", grande=reais(valor * quantia), sub=f"Hoje {lado}")
    if quantia != 1:
        return f"{quanto} em {nome.lower()} dá {reais(valor * quantia)}."
    return f"{nome} a {reais(valor)}, {lado} hoje."


# ---------- contas ----------

_CONTAS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.USub: operator.neg, ast.UAdd: operator.pos}


def _valor(no):
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return no.value
    if isinstance(no, ast.UnaryOp):
        return _CONTAS[type(no.op)](_valor(no.operand))
    if isinstance(no, ast.BinOp):
        a, b = _valor(no.left), _valor(no.right)
        if isinstance(no.op, ast.Pow):
            if abs(a) > 1e6 or abs(b) > 20:
                raise ValueError
            return a ** b
        return _CONTAS[type(no.op)](a, b)
    raise ValueError


def conta(texto):
    """Resolve uma conta escrita ou falada (sem acentos). Devolve None se não for uma conta."""
    t = re.sub(r"(?<=\d)\.(?=\d{3}(?:\D|$))", "", texto).replace(",", ".")
    for de, para in ((r"(\d+(?:\.\d+)?) ?(?:%|por cento) (?:de|do|da) ", r"\1/100*"), (r"raiz(?: quadrada)? de (\d+(?:\.\d+)?)", r"(\1)**0.5"),
                     (r"(\d+(?:\.\d+)?) ao quadrado", r"\1**2"), (r"(\d+(?:\.\d+)?) ao cubo", r"\1**3"), (r"\belevado a\b|\^", "**"), (r"\bdividido por\b|÷", "/"),
                     (r"\b(?:vezes|multiplicado por)\b|(?<=\d) ?x ?(?=\d)|×", "*"), (r"\bmais\b", "+"), (r"\bmenos\b", "-")):
        t = re.sub(de, para, t)
    if not re.fullmatch(r"[\d.\s()+\-*/]{3,120}", t) or not re.search(r"\d\s*\)*\s*[+\-*/]", t):
        return None
    try:
        r = _valor(ast.parse(t.strip(), mode="eval").body)
    except ZeroDivisionError:
        return "Não dá para dividir por zero."
    except (ValueError, SyntaxError, KeyError, OverflowError, RecursionError, TypeError):
        return None
    if isinstance(r, complex) or abs(r) > 1e15:
        return None
    escrito = f"{r:,.4f}".rstrip("0").rstrip(".").translate(str.maketrans(",.", ".,"))
    servicos.mostrar("dado", icone="🧮", rotulo=texto[:40], grande=escrito, sub="Resultado")
    return f"Dá {escrito}."


# ---------- tradução (mymemory.translated.net) ----------

IDIOMAS = {"ingles": "en", "espanhol": "es", "frances": "fr", "italiano": "it", "alemao": "de", "japones": "ja", "chines": "zh-CN", "coreano": "ko",
           "russo": "ru", "portugues": "pt-BR"}

NOMES_IDIOMAS = {"ingles": "inglês", "frances": "francês", "alemao": "alemão", "japones": "japonês", "chines": "chinês", "portugues": "português"}


def traduzir(texto, idioma):
    if len(texto) > 450:
        raise ValueError("Consigo traduzir até 450 letras por vez.")
    para = IDIOMAS[idioma]
    r = servicos._json("https://api.mymemory.translated.net/get", q=texto, langpair=("en|pt-BR" if para == "pt-BR" else f"pt-BR|{para}"))
    if r.get("responseStatus") != 200:
        raise ValueError("O tradutor não respondeu agora. Tente de novo mais tarde.")
    t = r["responseData"]["translatedText"]
    servicos.mostrar("dado", icone="🌐", rotulo="Em " + NOMES_IDIOMAS.get(idioma, idioma), grande=t, sub=texto)
    return t


# ---------- arquivos ----------

achados = []  # últimos resultados; a página abre pelo número, nunca por caminho


def abrir_seguro(p):
    """Documentos abrem direto; programas e atalhos só aparecem selecionados na pasta."""
    p = Path(p)
    if not p.exists():
        raise ValueError("Esse arquivo não existe mais.")
    if p.is_file() and p.suffix.lower() in computador.EXECUTAVEIS:
        subprocess.Popen(f'explorer.exe /select,"{p}"')
        return f"{p.name} é um programa. Mostrei onde ele está para você decidir."
    os.startfile(p)
    return f"Abrindo {p.name}."


def ultimo_download():
    pasta = acoes.pasta_windows("downloads")
    arquivos = [a for a in pasta.iterdir() if a.is_file() and a.suffix.lower() not in (".tmp", ".crdownload", ".part", ".ini")]
    if not arquivos:
        return "A pasta Downloads está vazia."
    return abrir_seguro(max(arquivos, key=lambda a: a.stat().st_mtime))


def procurar_arquivo(nome, limite=5):
    palavras, fim, notas = acoes.sem_acento(nome).split(), time.monotonic() + limite, []
    for chave in ("area de trabalho", "documentos", "downloads", "imagens"):
        for raiz, pastas, arquivos in os.walk(acoes.pasta_windows(chave)):
            pastas[:] = [p for p in pastas if not p.startswith((".", "$")) and p not in ("node_modules", "__pycache__", "venv")]
            for a in arquivos:
                if all(p in acoes.sem_acento(a) for p in palavras):
                    c = os.path.join(raiz, a)
                    try:
                        notas.append((os.stat(c).st_mtime, c))
                    except OSError:
                        pass
            if time.monotonic() > fim:
                break
    unicos = dict.fromkeys(c for _, c in sorted(notas, reverse=True))
    achados[:] = list(unicos)[:6]
    if not achados:
        return f"Não achei nenhum arquivo com {nome} na área de trabalho, documentos, downloads ou imagens."
    servicos.mostrar("arquivos", arquivos=[{"nome": Path(c).name, "pasta": str(Path(c).parent)} for c in achados])
    return f"Achei {len(achados)} {'arquivo' if len(achados) == 1 else 'arquivos'}. Clique no que quiser abrir."


def abrir_achado(i):
    if not isinstance(i, int) or isinstance(i, bool) or not 0 <= i < len(achados):
        raise ValueError("Procure o arquivo de novo.")
    return abrir_seguro(achados[i])


# ---------- gaveta e gravações ----------

GAVETA = dados.PASTA / "gaveta"
LIMITE_GAVETA = 500 * 1024 * 1024


def nome_limpo(nome, padrao="arquivo"):
    nome = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(nome)).strip(" .")[-120:] or padrao
    return "_" + nome if re.fullmatch(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?", nome) else nome


def _livre(pasta, nome):
    p, n = pasta / nome, 2
    while p.exists():
        p, n = pasta / f"{Path(nome).stem} ({n}){Path(nome).suffix}", n + 1
    return p


def _copiar(origem, tamanho, destino, modo):
    with open(destino, modo) as f:
        while tamanho > 0:
            parte = origem.read(min(tamanho, 1 << 20))
            if not parte:
                raise ValueError("O envio foi interrompido.")
            f.write(parte)
            tamanho -= len(parte)


def listar_gaveta():
    if not GAVETA.is_dir():
        return []
    itens = sorted((p for p in GAVETA.iterdir() if p.is_file() and p.suffix != ".parcial"), key=lambda p: -p.stat().st_mtime)
    return [{"nome": p.name, "tamanho": p.stat().st_size, "link": p.suffix.lower() == ".url"} for p in itens[:60]]


def guardar(nome, origem, tamanho):
    if tamanho > LIMITE_GAVETA:
        raise ValueError("A gaveta aceita arquivos de até 500 MB.")
    GAVETA.mkdir(parents=True, exist_ok=True)
    parcial = GAVETA / f"{dados.novo_id()}.parcial"
    try:
        _copiar(origem, tamanho, parcial, "wb")
        os.replace(parcial, _livre(GAVETA, nome_limpo(nome)))
    finally:
        parcial.unlink(missing_ok=True)


def guardar_link(url):
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.netloc or re.search(r"\s", url):
        raise ValueError("Só guardo endereços http ou https.")
    GAVETA.mkdir(parents=True, exist_ok=True)
    _livre(GAVETA, nome_limpo(u.netloc + u.path.rstrip("/").replace("/", " "), "link")[:80] + ".url").write_text(f"[InternetShortcut]\nURL={url}\n", encoding="utf-8")


def _da_gaveta(nome):
    p = GAVETA / str(nome)
    if p.name != nome or not p.is_file():
        raise ValueError("Esse item não está mais na gaveta.")
    return p


def usar_gaveta(acao, nome):
    if acao == "pasta":
        GAVETA.mkdir(parents=True, exist_ok=True)
        os.startfile(GAVETA)
        return "Abri a pasta da gaveta."
    p = _da_gaveta(nome)
    link = re.search(r"^URL=(https?://\S+)$", p.read_text(encoding="utf-8"), re.M) if p.suffix.lower() == ".url" and p.stat().st_size < 9000 else None
    if acao == "abrir":
        if link:
            webbrowser.open(link[1])
            return "Abri o link."
        return abrir_seguro(p)
    if acao == "copiar":  # como o Ctrl+C no Explorador: depois é só colar no WhatsApp, no e-mail ou em uma pasta
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "Set-Clipboard -Value $env:BRAZ_ITEM" if link else "Set-Clipboard -LiteralPath $env:BRAZ_ITEM"],
                       env={**os.environ, "BRAZ_ITEM": link[1] if link else str(p)}, creationflags=acoes.SEM_JANELA, timeout=20, check=True)
        return "Copiado. Agora é só colar com Ctrl+V."
    if acao == "apagar":
        p.unlink()
        return "Tirei da gaveta."
    raise ValueError("Ação inválida.")


_gravando = {}


def gravar_parte(id_, origem, tamanho, formato, fim):
    """Recebe o vídeo em partes; a última move o arquivo para Vídeos\\Braz."""
    if not re.fullmatch(r"[a-z0-9]{8,20}", id_) or formato not in ("mp4", "webm"):
        raise ValueError("Gravação inválida.")
    pasta = Path.home() / "Videos" / "Braz" if "BRAZ_DADOS" not in os.environ else dados.PASTA / "videos"
    pasta.mkdir(parents=True, exist_ok=True)
    parcial = _gravando.setdefault(id_, pasta / f"{id_}.parcial")
    if tamanho:
        if shutil.disk_usage(pasta).free < tamanho + 500 * 1024 * 1024:
            raise ValueError("O disco está quase cheio. Parei a gravação.")
        _copiar(origem, tamanho, parcial, "ab")
    if not fim:
        return {}
    _gravando.pop(id_)
    if not parcial.exists():
        raise ValueError("A gravação ficou vazia.")
    final = _livre(pasta, f"Tela {datetime.now():%Y-%m-%d %H-%M-%S}.{formato}")
    os.replace(parcial, final)
    achados[:] = [str(final)]
    return {"nome": final.name, "pasta": str(pasta)}


# ---------- atalhos ensinados ----------

def _alvo_valido(alvo):
    alvo = alvo.strip().strip('"')
    if re.match(r"https?://", alvo, re.I) or re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?(?:/\S*)?|[\w-]+(?:\.[\w-]+)+(?:/\S*)?", alvo) and not Path(alvo).exists():
        url = alvo if "://" in alvo else ("http://" if alvo[0].isdigit() else "https://") + alvo
        if not urlparse(url).netloc or re.search(r"\s", url):
            raise ValueError("Esse endereço não parece certo.")
        return url
    p = Path(alvo)
    if alvo.startswith(("\\\\", "//")) or not p.is_absolute() or not p.exists():
        raise ValueError("Escreva um site ou escolha um programa ou pasta que exista neste computador.")
    return str(p)


def ensinar(nome, alvo):
    nome = nome.strip()[:60]
    if not nome:
        raise ValueError("Dê um nome para o atalho.")
    alvo = _alvo_valido(alvo)
    for a in dados.ler("atalhos"):
        if acoes.sem_acento(a["nome"]) == acoes.sem_acento(nome):
            dados.remover("atalhos", a["id"])
    dados.adicionar("atalhos", {"nome": nome, "alvo": alvo})


def abrir_atalho(nome):
    """Abre um atalho ensinado pela pessoa. Devolve None se não houver."""
    n = re.sub(r"^(?:o|a|os|as|meu|minha)\s+", "", acoes.sem_acento(nome).strip(" .!?"))
    a = next((a for a in dados.ler("atalhos") if re.sub(r"^(?:o|a|os|as|meu|minha)\s+", "", acoes.sem_acento(a["nome"])) == n), None)
    if not a:
        return None
    if a["alvo"].startswith(("http://", "https://")):
        webbrowser.open(a["alvo"])
    elif Path(a["alvo"]).exists():
        os.startfile(a["alvo"])
    else:
        return f"O atalho {a['nome']} aponta para algo que não existe mais."
    return f"Abrindo {a['nome']}."


def escolher(tipo):
    """Janela do Windows para escolher programa ou pasta, em processo próprio."""
    if tipo not in ("arquivo", "pasta"):
        raise ValueError("Escolha inválida.")
    r = subprocess.run([sys.executable, str(Path(__file__).with_name("braz.py")), "--escolher", tipo], capture_output=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"}, creationflags=acoes.SEM_JANELA, timeout=300)
    return r.stdout.strip()


# ---------- e-mail, só leitura ----------

SERVIDORES = {"gmail.com": "imap.gmail.com", "googlemail.com": "imap.gmail.com", "yahoo.com": "imap.mail.yahoo.com", "yahoo.com.br": "imap.mail.yahoo.com",
              "icloud.com": "imap.mail.me.com", "me.com": "imap.mail.me.com", "uol.com.br": "imap.uol.com.br", "bol.com.br": "imap.bol.com.br",
              "terra.com.br": "imap.terra.com.br"}


def _entrar(endereco, senha):
    dominio = endereco.rsplit("@", 1)[-1].lower()
    if dominio.split(".")[0] in ("outlook", "hotmail", "live", "msn"):
        raise ValueError("A Microsoft não permite mais esse tipo de conexão em contas Outlook e Hotmail.")
    if dominio not in SERVIDORES:
        raise ValueError("Funciona com Gmail, Yahoo, iCloud, UOL, BOL e Terra.")
    try:
        c = imaplib.IMAP4_SSL(SERVIDORES[dominio], timeout=20)
    except OSError:
        raise ValueError("Não consegui conectar ao servidor de e-mail.") from None
    try:
        c.login(endereco, senha)
    except (imaplib.IMAP4.error, UnicodeError):
        c.shutdown()
        raise ValueError("O e-mail não aceitou o acesso. Confira o endereço e a senha de app.") from None
    return c


def conectar_email(endereco, senha):
    endereco, senha = endereco.strip(), senha.replace(" ", "").strip()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", endereco) or not senha:
        raise ValueError("Informe o endereço e a senha de app.")
    _entrar(endereco, senha).logout()
    dados.salvar_email(endereco, senha)


def _corpo(msg):
    parte = msg.get_body(preferencelist=("plain", "html"))
    if parte is None:
        return ""
    try:
        t = parte.get_content()
    except (LookupError, UnicodeError, ValueError):
        return ""
    if parte.get_content_type() == "text/html":
        t = re.sub(r"(?s)<(script|style).*?</\1>|<[^>]+>", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def ler_emails(quantos=5):
    """Últimos não lidos. A caixa abre em modo somente leitura: nada é marcado, apagado ou enviado."""
    conta_ = dados.conta_email()
    if not conta_:
        return None
    c = _entrar(*conta_)
    try:
        c.select("INBOX", readonly=True)
        ids = c.search(None, "UNSEEN")[1][0].split()
        lista = []
        for i in reversed(ids[-quantos:]):
            bruto = c.fetch(i, "(BODY.PEEK[]<0.200000>)")[1][0][1]
            m = email.message_from_bytes(bruto, policy=email.policy.default)
            nome, endereco = parseaddr(str(m["from"] or ""))
            lista.append({"de": nome or endereco, "assunto": str(m["subject"] or "sem assunto")[:150], "texto": _corpo(m)[:1200]})
        return {"total": len(ids), "lista": lista}
    except imaplib.IMAP4.error:
        raise ValueError("Não consegui ler a caixa de entrada agora.") from None
    finally:
        try:
            c.logout()
        except (imaplib.IMAP4.error, OSError):
            pass


def falar_emails():
    r = ler_emails()
    if r is None:
        servicos.mostrar("painel", secao="ajustes")
        return "Conecte seu e-mail em Configurações. Eu só leio, nunca envio nem apago."
    if not r["total"]:
        return "Nenhum e-mail novo."
    return f"Você tem {r['total']} {'e-mail novo' if r['total'] == 1 else 'e-mails novos'}. " + " ".join(f"{e['de']}: {e['assunto']}." for e in r["lista"])
