"""Assistente Kon: servidor local, lembretes e janela do aplicativo."""
import json
import logging
import os
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from datetime import date, datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import atualizar
import conexoes
import dados
import extras
import ia_local
import janela
import parada
import saude
import servicos

PORTA = int(os.environ.get("BRAZ_PORTA", 47823))
ENDERECO = f"http://127.0.0.1:{PORTA}"
AQUI = Path(__file__).resolve().parent
SENHA_DA_SESSAO = secrets.token_urlsafe(32)
LIMITE = 30 * 1024 * 1024
ANTIGA = "Assistente Kon (janela antiga)"
_codigo = ""  # identifica a janela atual; as outras se fecham para não disputar a ilha
_janela_pronta = threading.Event()
_servidor = None


def servico_dpi():
    import ctypes

    ctypes.windll.shcore.SetProcessDpiAwareness(2)


def alerta(texto):
    """Janela de lembrete, em processo próprio (python braz.py --alerta texto)."""
    import tkinter as tk
    import winsound

    servico_dpi()
    j = tk.Tk()
    j.title("Assistente Kon")
    j.configure(bg="#07070b", padx=28, pady=22)
    j.attributes("-topmost", True)
    tk.Label(j, text="KON", bg="#07070b", fg="#ff7d47", font=("Segoe UI Semibold", 11)).pack(anchor="w")
    tk.Label(j, text=texto, bg="#07070b", fg="#f5f5f7", font=("Segoe UI Semibold", 17), wraplength=380,
             justify="left").pack(anchor="w", pady=(4, 18))
    b = tk.Button(j, text="Ok, entendi", command=j.destroy, bg="#ff7d47", fg="#160803", relief="flat",
                  font=("Segoe UI Semibold", 11), padx=16, pady=6)
    b.pack(anchor="e")
    b.focus_set()
    j.bind("<Return>", lambda _: j.destroy())
    j.update_idletasks()
    j.geometry(f"+{j.winfo_screenwidth() - j.winfo_width() - 32}+{j.winfo_screenheight() - j.winfo_height() - 96}")
    winsound.PlaySound("SystemExclamation", winsound.SND_ALIAS | winsound.SND_ASYNC)
    j.mainloop()


def escolher(tipo):
    """Janela do Windows para escolher (python braz.py --escolher arquivo|pasta)."""
    import tkinter as tk
    from tkinter import filedialog

    servico_dpi()
    j = tk.Tk()
    j.withdraw()
    j.attributes("-topmost", True)
    titulo = "Escolha para ensinar ao Kon"
    print(filedialog.askdirectory(parent=j, title=titulo) if tipo == "pasta" else filedialog.askopenfilename(parent=j, title=titulo))


def avisar(texto, tipo):
    """Mostra na ilha; sem a ilha aberta, usa a janelinha de aviso."""
    conexoes.avisar_celular(("⏱️ " if tipo == "timer" else "🔔 ") + texto)
    if conexoes.trancado():
        texto = "Você tem um lembrete" if tipo == "lembrete" else "O timer acabou"
    servicos.publicar("aviso", texto=texto, motivo=tipo, hora=f"{datetime.now():%H:%M}")
    if not janela.viva():
        subprocess.Popen([sys.executable, str(AQUI / "braz.py"), "--alerta", texto])


def vigiar_lembretes():
    while True:
        try:
            agora = datetime.now()
            for item in dados.colher_vencidos(agora):
                atraso = (agora - datetime.fromisoformat(item["quando"])).total_seconds()
                texto = item["texto"] + (f" (era às {item['quando'][11:16]})" if atraso > 120 else "")
                avisar(texto, "lembrete")
            for item in dados.colher_timers(agora):
                avisar(f"O timer acabou: {item['texto']}" if item["texto"] else "O timer acabou", "timer")
        except Exception:
            logging.exception("lembretes")
        time.sleep(1)


PRIVADO = {"nome": "", "copiados": [], "gaveta": [], "atalhos": [], "email": "", "tarefas": [], "habitos": [], "timers": [], "rotinas": [], "lembretes": [], "memorias": [],
           "contatos": [], "conversas": [], "mensagens": [], "conexoes": {}, "codigo_telegram": "", "preferida": "", "cidade": None}
_hello = None


def estado():
    """Trancado, mostra só o necessário para desenhar a ilha."""
    return {**_estado(), **(PRIVADO if conexoes.trancado() else {})}


def _estado():
    global _hello
    import cerebro

    if _hello is None:
        _hello = conexoes.tem_hello()

    cfg = dados.ler("config")
    provedor, modelo = cerebro.escolha()
    return {
        "ia": cerebro.tem_acesso() or ia_local.embutida() and cerebro.escolha()[0] in ("auto", "local"),
        "ia_embutida": ia_local.embutida(),
        "ia_baixa": ia_local.situacao(),
        "atualizacao": atualizar.situacao(),
        "ia_pronta": cfg.get("ia_pronta", True) is True,
        "provedor": provedor,
        "modelo": modelo,
        "provedores": {p: {**d, "tem_chave": bool(cfg.get(dados.CAMPO_CHAVE.get(p)))} for p, d in cerebro.provedores().items()},
        "pesquisa_web": cfg.get("pesquisa_web", True),
        "acesso_total": cfg.get("acesso_total") is True,
        "nome": cfg.get("nome", ""),
        "cidade": cfg.get("cidade"),
        "preferida": cfg.get("preferida", ""),
        "guardar_copiados": cfg.get("copiados") is True,
        "copiados": servicos.copiados,
        "gaveta": extras.listar_gaveta(),
        "atalhos": dados.ler("atalhos"),
        "email": dados.ler("email").get("endereco", ""),
        "conexoes": conexoes.ligadas(),
        "codigo_telegram": conexoes.codigo_do_telegram(),
        "whatsapp": cfg.get("whatsapp") is True,
        "voz": _voz,
        "sempre_ouvir": cfg.get("sempre_ouvir") is True,
        "mensagens": conexoes.mensagens,
        "tem_pin": conexoes.tem_pin(),
        "trancado": conexoes.trancado(),
        "hello": _hello,
        "tarefas": dados.ler("tarefas"),
        "habitos": [{**h, "hoje": date.today().isoformat() in h["dias"], "sequencia": dados.sequencia(h["dias"], date.today())}
                    for h in dados.ler("habitos")],
        "timers": sorted(dados.ler("timers"), key=lambda i: i["fim"]),
        "rotinas": dados.ler("rotinas"),
        "pontos": dados.ler("progresso")["pontos"],
        "musica": servicos.musica,
        "volume": servicos.ler_volume(),
        "uso": saude.uso_agora(),
        "ilha": janela.viva(),
        "lembretes": sorted(dados.ler("lembretes"), key=lambda i: i["quando"]),
        "memorias": dados.ler("memorias"),
        "contatos": dados.ler("contatos"),
        "conversas": [{"id": c["id"], "titulo": c["titulo"]} for c in dados.ler("conversas")],
    }


def mensagem(corpo):
    id_ = corpo.get("conversa")
    with parada.pedido(str(corpo.get("pedido") or secrets.token_hex(8))) as p:
        try:
            return _mensagem(corpo)
        except (Exception, parada.Parado):
            if not p.parou:  # a conexão cortada de propósito também chega aqui como erro
                raise
            # fica na conversa, para a pessoa poder dizer "não, faz de outro jeito"
            id_ = dados.registrar_troca(id_, corpo["texto"].strip() or "(anexo)", "(Parei antes de terminar, porque você me interrompeu.)")
            return {"resposta": "Parei.", "origem": "parado", "conversa": id_}


def parar(corpo):
    parada.parar(_texto(corpo, "pedido", 60))
    return {}


def _mensagem(corpo):
    import cerebro
    import comandos

    texto = corpo.get("texto") or ""
    if not isinstance(texto, str):
        raise ValueError("Mensagem inválida.")
    texto = texto.strip()
    anexos = corpo.get("anexos") or []
    id_ = corpo.get("conversa")
    if not texto and not anexos:
        raise ValueError("Mensagem vazia.")
    texto = texto or "O que é isto?"
    origem, usados = "local", []
    servicos.novo_pedido()
    try:
        resposta = None if anexos else comandos.executar(texto)
        if resposta is None:
            origem = "ia"
            resposta, usados = cerebro.responder(texto, id_, anexos)
    except Exception as e:
        parada.conferir()
        if not isinstance(e, cerebro.SemAcesso):
            logging.exception("mensagem")
        # Erros não entram no histórico, para não confundir as próximas respostas.
        return {"resposta": cerebro.explicar_erro(e), "origem": "erro", "conversa": id_}
    nomes = ", ".join(a["nome"] for a in anexos)
    id_ = dados.registrar_troca(id_, f"{texto} [{nomes}]" if nomes else texto, resposta)
    cerebro.lembrar_anexos(id_, usados)
    return {"resposta": resposta, "origem": origem, "conversa": id_, "cartao": servicos.cartao()}


def apagar(corpo):
    import cerebro

    if corpo["lista"] not in ("lembretes", "memorias", "contatos", "conversas", "tarefas", "habitos", "timers", "rotinas", "atalhos"):
        raise ValueError("Lista inválida.")
    dados.remover(corpo["lista"], corpo["id"])
    cerebro.esquecer_anexos(corpo["id"])
    return estado()


def configurar(corpo):
    import cerebro
    import computador

    if "modelo" in corpo and not cerebro.provedor_do(corpo["modelo"]):
        raise ValueError("Modelo inválido.")
    if corpo.get("chave"):
        dona, destino = cerebro.dona_da_chave(corpo["chave"].strip()), corpo.get("provedor", "claude")
        if destino not in dados.CAMPO_CHAVE:
            raise ValueError("Essa opção não usa chave.")
        if dona and dona != destino or destino == "claude" and not dona:
            nome = cerebro.PROVEDORES[destino]["nome"]
            raise ValueError(f"Essa chave é do {cerebro.PROVEDORES[dona]['nome']}, não do {nome}." if dona else f"Essa chave não parece ser do {nome}.")
    if not all(isinstance(corpo.get(c, False), bool) for c in ("acesso_total", "pesquisa_web", "copiados", "whatsapp", "sempre_ouvir", "atualizar_sozinho", "ia_pronta")):
        raise ValueError("Valor inválido.")
    if not all(isinstance(corpo.get(c) or "", str) for c in ("nome", "preferida", "cidade", "chave")):
        raise ValueError("Valor inválido.")
    if "cidade" in corpo:
        nome = (corpo["cidade"] or "").strip()
        corpo["cidade"] = servicos.achar_cidade(nome) if nome else None
        if nome and not corpo["cidade"]:
            raise ValueError(f"Não encontrei a cidade {nome}.")
    for campo in ("nome", "preferida"):
        if campo in corpo:
            corpo[campo] = str(corpo[campo]).strip()[:80]
    if corpo.get("whatsapp") is True and not conexoes.pode_ler_avisos():
        raise ValueError("O Windows não deixa ler as notificações. Libere em Configurações, Privacidade, Notificações.")
    dados.salvar_config(corpo)
    if corpo.get("copiados") is False:
        servicos.copiados.clear()
    if corpo.get("acesso_total") is False:
        computador.negar_todas()
    return estado()


def decidir(corpo):
    import computador

    computador.decidir(corpo["id"], corpo["permitir"])
    return {}


def contato(corpo):
    nome, telefone = corpo["nome"].strip(), corpo["telefone"].strip()
    if not nome or len([c for c in telefone if c.isdigit()]) < 12:
        raise ValueError("Informe o nome e o número com 55 e DDD.")
    dados.adicionar("contatos", {"nome": nome, "telefone": telefone})
    return estado()


def _texto(corpo, campo="texto", limite=300):
    valor = corpo[campo]
    if not isinstance(valor, str):
        raise ValueError("Valor inválido.")
    valor = valor.strip()[:limite]
    if not valor:
        raise ValueError("Escreva alguma coisa primeiro.")
    return valor


def tarefa(corpo):
    if "id" in corpo:
        dados.marcar_tarefa(corpo["id"], corpo["feita"] is True)
    else:
        dados.adicionar("tarefas", {"texto": _texto(corpo), "feita": ""})
    return estado()


def habito(corpo):
    if "id" in corpo:
        dados.marcar_habito(corpo["id"], corpo["feito"] is True)
    else:
        dados.adicionar("habitos", {"texto": _texto(corpo), "dias": []})
    return estado()


def timer(corpo):
    segundos = int(corpo["segundos"])
    if not 1 <= segundos <= 86400:
        raise ValueError("O timer pode ter de 1 segundo a 24 horas.")
    dados.criar_timer(segundos, str(corpo.get("texto", "")).strip()[:120])
    return estado()


def memoria(corpo):
    dados.adicionar("memorias", {"texto": _texto(corpo)})
    return estado()


def lembrete(corpo):
    quando = datetime.fromisoformat(corpo["quando"]).replace(tzinfo=None)
    if quando <= datetime.now():
        raise ValueError("Esse horário já passou.")
    dados.criar_lembrete(_texto(corpo), quando, corpo.get("diario") is True)
    return estado()


def rotina(corpo):
    import comandos

    if "id" in corpo:
        servicos.novo_pedido()
        r = next((r for r in dados.ler("rotinas") if r["id"] == corpo["id"]), None)
        if not r:
            raise ValueError("Rotina não encontrada.")
        return {"resposta": comandos.executar_rotina(r), "cartao": servicos.cartao()}
    passos = [str(p).strip()[:300] for p in corpo["passos"] if str(p).strip()][:12]
    if not passos:
        raise ValueError("Escreva pelo menos um passo.")
    dados.adicionar("rotinas", {"nome": _texto(corpo, "nome", 60), "passos": passos})
    return estado()


def midia(corpo):
    import acoes

    acoes.midia(corpo["acao"])
    return {}


def volume(corpo):
    servicos.definir_volume(corpo["valor"])
    return {}


def ilha(corpo):
    if "soltos" in corpo:
        janela.soltar(corpo["soltos"])
    if "cartoes" in corpo:
        janela.moldar(corpo["cartoes"], corpo.get("ja") is True, corpo.get("cores"))
    if corpo.get("focar") is True:
        janela.focar()
    return {}


def verificar(_):
    saude.verificar()
    return {}


def abrir(corpo):
    if "noticia" in corpo:
        servicos.abrir_noticia(corpo["noticia"])
    elif "achado" in corpo:
        return {"resposta": extras.abrir_achado(corpo["achado"])}
    elif "ajuda" in corpo:
        import acoes

        acoes.abrir_site(AJUDA[corpo["ajuda"]])
    else:
        saude.abrir(corpo["alvo"])
    return {}


AJUDA = {"gemini": "https://aistudio.google.com/apikey", "groq": "https://console.groq.com/keys", "claude": "https://platform.claude.com/settings/keys",
         "openai": "https://platform.openai.com/api-keys", "local": "https://ollama.com/download", "email": "https://myaccount.google.com/apppasswords",
         "telegram": "https://t.me/BotFather", "notion": "https://www.notion.so/profile/integrations", "github": "https://github.com/settings/personal-access-tokens/new",
         "zapier": "https://zapier.com/apps/webhook/integrations", "casa": "https://www.home-assistant.io/docs/authentication/"}


def gaveta(corpo):
    if "link" in corpo:
        extras.guardar_link(_texto(corpo, "link", 2000))
        return estado()
    resposta = extras.usar_gaveta(corpo["acao"], corpo.get("nome"))
    return {**estado(), "resposta": resposta}


def atalho(corpo):
    if "escolher" in corpo:
        return {"caminho": extras.escolher(corpo["escolher"])}
    if "testar" in corpo:
        return {"resposta": extras.abrir_atalho(_texto(corpo, "testar")) or "Atalho não encontrado."}
    extras.ensinar(_texto(corpo, "nome", 60), _texto(corpo, "alvo", 1000))
    return estado()


def correio(corpo):
    if corpo.get("sair") is True:
        dados.salvar_email("", "")
    else:
        extras.conectar_email(_texto(corpo, "endereco"), _texto(corpo, "senha"))
    return estado()


def conectar(corpo):
    if corpo.get("sair") is True:
        conexoes.sair(corpo["servico"])
    else:
        conexoes.conectar(corpo["servico"], corpo)
    return estado()


def recado(corpo):
    """Mensagens do WhatsApp: rascunho da IA ou abrir a resposta pronta."""
    import acoes
    import cerebro

    m = next((m for m in conexoes.mensagens if m["id"] == corpo["id"]), None)
    if not m:
        raise ValueError("Essa mensagem não está mais aqui.")
    if corpo.get("sugerir") is True:
        try:
            return {"resposta": cerebro.sugerir_resposta(m["de"], m["texto"])}
        except Exception as e:
            raise ValueError(cerebro.explicar_erro(e)) from None
    return {"resposta": acoes.whatsapp(m["de"], _texto(corpo, limite=2000))}


def tranca(corpo):
    acao = corpo["acao"]
    if acao == "trancar":
        conexoes.trancar()
    elif acao == "destrancar":
        conexoes.destrancar(corpo.get("pin"), corpo.get("hello") is True)
    elif acao == "definir":
        conexoes.definir_pin(corpo.get("novo"), corpo.get("pin"))
    else:
        raise ValueError("Ação inválida.")
    return estado()


_conversa_do_celular = None


def pelo_celular(texto):
    global _conversa_do_celular
    import computador

    computador.pelo_celular(True)
    try:
        r = mensagem({"texto": texto, "conversa": _conversa_do_celular})
    finally:
        computador.pelo_celular(False)
    _conversa_do_celular = r["conversa"]
    servicos.publicar("mudou")
    return r["resposta"]


# O que ainda funciona com o Kon trancado.
LIVRES = {"/api/estado", "/api/eventos", "/api/andamento", "/api/ilha", "/api/midia", "/api/volume", "/api/tranca", "/api/voz", "/api/gravacao", "/api/encerrar", "/api/parar"}


def barrado(caminho, corpo=None):
    return conexoes.trancado() and (caminho not in LIVRES or caminho == "/api/tranca" and isinstance(corpo, dict) and corpo.get("acao") != "destrancar")


def baixar_ia(corpo):
    ia_local.baixar(_texto(corpo, "qual", 20))
    return estado()


def atualizacao(corpo):
    """Procura versão nova ou instala a que já foi baixada."""
    if corpo.get("acao") == "instalar":
        atualizar.aplicar()
        janela.fechar()
        threading.Thread(target=_servidor.shutdown, daemon=True).start()
    else:
        threading.Thread(target=atualizar.verificar, daemon=True).start()
    return {}


def avisar_versao(versao):
    servicos.publicar("aviso", motivo="versao", rotulo="Atualização", texto=f"A versão {versao} do Kon está pronta. Ela entra na próxima vez que você abrir, ou agora em Configurações.",
                      hora=f"{datetime.now():%H:%M}", fala="Tenho uma atualização pronta.")


def vigiar_ia():
    import cerebro

    cerebro.vigiar_ia()


def adiantar_ia():
    """Depois que a ilha aparece, carrega a biblioteca da IA em uso: a primeira pergunta não espera por isso."""
    import cerebro

    _janela_pronta.wait(60)
    time.sleep(2)
    __import__("anthropic" if cerebro.escolha()[0] == "claude" else "openai")


def aquecer(_):
    import cerebro

    threading.Thread(target=cerebro.aquecer, daemon=True).start()
    return {}


_voz = ""


def voz(corpo):
    """A página conta como está a escuta, para dar para descobrir por que não ouviu."""
    global _voz
    _voz = _texto(corpo, "estado", 40)
    if _voz != "ouvindo":
        logging.warning("escuta: %s", re.sub(r"[^a-z-]", "", _voz))
    return {}


def testar(corpo):
    import cerebro

    try:
        return cerebro.testar(_texto(corpo))
    except Exception as e:
        raise ValueError(cerebro.explicar_erro(e)) from None


ROTAS = {"/api/mensagem": mensagem, "/api/parar": parar, "/api/apagar": apagar, "/api/config": configurar, "/api/contato": contato,
         "/api/decidir": decidir, "/api/tarefa": tarefa, "/api/habito": habito, "/api/timer": timer, "/api/memoria": memoria,
         "/api/lembrete": lembrete, "/api/rotina": rotina, "/api/midia": midia, "/api/volume": volume, "/api/ilha": ilha,
         "/api/verificar": verificar, "/api/abrir": abrir, "/api/gaveta": gaveta, "/api/atalho": atalho,
         "/api/correio": correio, "/api/testar": testar, "/api/conectar": conectar, "/api/recado": recado, "/api/tranca": tranca, "/api/voz": voz, "/api/baixar_ia": baixar_ia, "/api/atualizacao": atualizacao, "/api/aquecer": aquecer}


def receber(url, origem, tamanho):
    """Arquivos chegam crus, em partes, sem passar inteiros pela memória."""
    q = {k: v[0] for k, v in parse_qs(url.query).items()}
    if url.path == "/api/guardar":
        extras.guardar(q.get("nome", ""), origem, tamanho)
        return estado()
    return extras.gravar_parte(q.get("id", ""), origem, tamanho, q.get("formato", ""), q.get("fim") == "1")


ARQUIVOS = {"/estilo.css": "text/css; charset=utf-8", "/app.js": "text/javascript; charset=utf-8",
            "/robo.js": "text/javascript; charset=utf-8", "/brasil.json": "application/json; charset=utf-8"}


class Pedido(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def _enviar(self, codigo, corpo, tipo="application/json; charset=utf-8"):
        if not isinstance(corpo, bytes):
            corpo = json.dumps(corpo, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(corpo)

    def _host_certo(self):
        return self.headers.get("Host") == f"127.0.0.1:{PORTA}"

    def _autorizado(self):
        # Impede que outros sites abertos no navegador comandem o computador.
        return self._host_certo() and secrets.compare_digest(
            self.headers.get("X-Braz", "").encode(), SENHA_DA_SESSAO.encode())

    def do_GET(self):
        url = urlparse(self.path)
        if not self._host_certo():
            return self._enviar(403, {"erro": "Acesso negado."})
        if url.path == "/":
            codigo = parse_qs(url.query).get("j", [""])[0]
            if codigo and codigo != _codigo:
                return self._enviar(200, f"<title>{ANTIGA}</title><script>close()</script>".encode(), "text/html; charset=utf-8")
            html = (AQUI / "web" / "index.html").read_text(encoding="utf-8")
            return self._enviar(200, html.replace("__SENHA__", SENHA_DA_SESSAO).replace("<title>Assistente Kon<", f"<title>Assistente Kon {codigo}<").encode(), "text/html; charset=utf-8")
        if url.path in ARQUIVOS:
            return self._enviar(200, (AQUI / "web" / url.path[1:]).read_bytes(), ARQUIVOS[url.path])
        if url.path == "/chamar" and self.headers.get("X-Braz-Abrir"):  # outro clique no atalho do aplicativo
            servicos.publicar("painel")
            return self._enviar(200, {"janela": janela.viva()})
        if url.path == "/ping":
            return self._enviar(200, {"app": "assistente-braz"})
        if not self._autorizado():
            return self._enviar(403, {"erro": "Acesso negado."})
        if barrado(url.path):
            return self._enviar(423, {"erro": "O Kon está trancado."})
        if url.path == "/api/estado":
            return self._enviar(200, estado())
        if url.path == "/api/andamento":
            import computador

            id_ = parse_qs(url.query).get("pedido", [""])[0]
            return self._enviar(200, {**computador.andamento(), "parcial": "" if conexoes.trancado() else parada.parcial(id_)})
        if url.path == "/api/eventos":
            try:
                desde = int(parse_qs(url.query).get("desde", ["-1"])[0])
            except ValueError:
                desde = -1
            _janela_pronta.wait(5)
            return self._enviar(200, servicos.esperar_eventos(desde))
        if url.path == "/api/verificacao":
            return self._enviar(200, saude.ler_estado())
        if url.path == "/api/conversa":
            c = dados.obter_conversa(parse_qs(url.query).get("id", [""])[0])
            return self._enviar(200, c) if c else self._enviar(404, {"erro": "Conversa não encontrada."})
        self._enviar(404, {"erro": "Não encontrado."})

    def do_POST(self):
        if not self._autorizado():
            return self._enviar(403, {"erro": "Acesso negado."})
        tamanho = self.headers.get("Content-Length") or "0"
        if not tamanho.isdecimal():
            return self._enviar(400, {"erro": "Pedido inválido."})
        tamanho, url = int(tamanho), urlparse(self.path)
        if barrado(url.path):
            self.close_connection = True
            return self._enviar(423, {"erro": "O Kon está trancado."})
        if url.path in ("/api/guardar", "/api/gravacao"):
            try:
                if tamanho > extras.LIMITE_GAVETA:
                    raise ValueError("A gaveta aceita arquivos de até 500 MB.")
                return self._enviar(200, receber(url, self.rfile, tamanho))
            except ValueError as e:
                self.close_connection = True
                return self._enviar(400, {"erro": str(e)})
            except OSError:
                logging.exception(url.path)
                self.close_connection = True
                return self._enviar(500, {"erro": "Não consegui salvar o arquivo."})
        if tamanho > LIMITE:
            return self._enviar(413, {"erro": "Arquivo grande demais."})
        corpo = self.rfile.read(tamanho)
        if self.path == "/api/encerrar":
            self._enviar(200, {})
            janela.fechar()
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return
        rota = ROTAS.get(self.path)
        if not rota:
            return self._enviar(404, {"erro": "Não encontrado."})
        try:
            corpo = json.loads(corpo)
            if not isinstance(corpo, dict):
                raise ValueError("Pedido inválido.")
            if barrado(self.path, corpo):
                raise ValueError("O Kon está trancado.")
            resposta = rota(corpo)
        except (ValueError, KeyError) as e:
            self._enviar(400, {"erro": str(e)})
        except (TypeError, AttributeError, OverflowError):
            logging.exception(self.path)
            self._enviar(400, {"erro": "Pedido inválido."})
        except Exception:
            logging.exception(self.path)
            self._enviar(500, {"erro": "Erro interno."})
        else:
            self._enviar(200, resposta)


class Servidor(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False


def abrir_janela():
    global _codigo
    _codigo = secrets.token_hex(4)  # único, para não confundir com outra janela de mesmo nome
    for raiz in ("ProgramFiles(x86)", "ProgramFiles"):
        edge = Path(os.environ.get(raiz, "")) / "Microsoft/Edge/Application/msedge.exe"
        if edge.exists():
            perfil = dados.PASTA.parent / "janela"
            subprocess.Popen([str(edge), f"--app={ENDERECO}/?j={_codigo}", f"--user-data-dir={perfil}", "--no-first-run",
                              "--window-position=0,-2000", "--autoplay-policy=no-user-gesture-required",
                              "--disable-background-timer-throttling", "--disable-backgrounding-occluded-windows",
                              "--disable-renderer-backgrounding",
                              # processos que o Edge deixa prontos para um navegador comum e que a ilha nunca usa
                              "--disable-features=SpareRendererForSitePerProcess,msEntityExtraction,msEntityExtractionProactive"])
            janela.preparar(f"Assistente Kon {_codigo}")
            _janela_pronta.set()
            time.sleep(3)
            janela.fechar_outras(ANTIGA)
            return
    _janela_pronta.set()
    webbrowser.open(ENDERECO)


def ja_aberto():
    try:
        with urllib.request.urlopen(f"{ENDERECO}/ping", timeout=1) as r:
            return json.load(r).get("app") == "assistente-braz"
    except (OSError, ValueError):
        return False


def chamar_aberto():
    """O Kon já roda: abre o painel dele, ou recria a janela se ela foi fechada."""
    pedido = urllib.request.Request(f"{ENDERECO}/chamar", headers={"X-Braz-Abrir": "1"})
    with urllib.request.urlopen(pedido, timeout=5):
        pass


def cuidar_da_janela():
    """Se a janela da ilha for fechada, abre de novo quando a pessoa chamar."""
    n = servicos.esperar_eventos(-1)["n"]
    while True:
        r = servicos.esperar_eventos(n)
        n = r["n"]
        if any(e["tipo"] in ("painel", "chamar") for e in r["eventos"]) and not janela.viva():
            abrir_janela()


def main():
    global _servidor
    if len(sys.argv) > 2 and sys.argv[1] == "--alerta":
        return alerta(sys.argv[2])
    if len(sys.argv) > 2 and sys.argv[1] == "--escolher":
        return escolher(sys.argv[2])
    if ja_aberto():
        return chamar_aberto()
    servico_dpi()
    dados.PASTA.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=dados.PASTA / "erros.log", level=logging.WARNING, encoding="utf-8",
                        format="%(asctime)s %(message)s")
    if atualizar.ao_abrir():
        return  # o instalador troca os arquivos e abre o Kon de novo
    servidor = _servidor = Servidor(("127.0.0.1", PORTA), Pedido)
    threading.Thread(target=vigiar_ia, daemon=True).start()
    threading.Thread(target=atualizar.vigiar, args=(avisar_versao,), daemon=True).start()
    threading.Thread(target=vigiar_lembretes, daemon=True).start()
    threading.Thread(target=adiantar_ia, daemon=True).start()
    if conexoes.tem_pin():
        conexoes.trancar()  # abre sempre trancado
    threading.Thread(target=conexoes.vigiar_telegram, args=(pelo_celular,), daemon=True).start()
    for vigia in (conexoes.vigiar_whatsapp, servicos.vigiar_musica, servicos.vigiar_copiados, saude.medir_sempre):
        threading.Thread(target=vigia, daemon=True).start()
    if "--sem-janela" in sys.argv:
        _janela_pronta.set()
    else:
        for tarefa_de_fundo in (janela.animar_sempre, servicos.vigiar_atalho, abrir_janela, cuidar_da_janela):
            threading.Thread(target=tarefa_de_fundo, daemon=True).start()
    if ia_local.embutida() and not ia_local.modelo_pronto():
        ia_local.baixar()
    elif ia_local.embutida():
        aquecer({})  # acorda a IA já na abertura; a primeira vez é demorada
    try:
        servidor.serve_forever()
    finally:
        ia_local.parar()


if __name__ == "__main__":
    main()
