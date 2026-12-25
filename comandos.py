"""Comandos em português resolvidos no próprio computador, sem IA e sem custo."""
import difflib
import logging
import re
from datetime import datetime, timedelta

import acoes
import conexoes
import dados
import extras
import parada
import saude
import servicos
from acoes import sem_acento

DIAS = ["segunda", "terca", "quarta", "quinta", "sexta", "sabado", "domingo"]
NOMES_DIAS = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira", "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
NUMEROS = {"um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5, "seis": 6,
           "sete": 7, "oito": 8, "nove": 9, "dez": 10, "quinze": 15, "vinte": 20, "trinta": 30,
           "quarenta": 40, "cinquenta": 50, "sessenta": 60, "setenta": 70, "oitenta": 80, "noventa": 90, "cem": 100}
_NUM = r"(\d+|" + "|".join(NUMEROS) + ")"
# horas e minutos ditos por extenso: "às vinte e duas e quinze", "às oito e meia"
_EXTENSO = {**NUMEROS, "onze": 11, "doze": 12, "treze": 13, "quatorze": 14, "catorze": 14, "dezesseis": 16, "dezessete": 17, "dezoito": 18, "dezenove": 19}
_NOME_HORA = (r"(?:vinte(?:\s+e\s+(?:uma|duas|tres)\b)?|uma|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|quatorze|catorze|quinze"
              r"|dezesseis|dezessete|dezoito|dezenove)\b")
_NOME_NUMERO = r"(?:(?:vinte|trinta|quarenta|cinquenta)\s+e\s+(?:uma?|dois|duas|tres|quatro|cinco|seis|sete|oito|nove)|" + "|".join(_EXTENSO) + r")\b"
_QUANTO = r"(?:\d+|" + _NOME_NUMERO + ")"
_MINUTOS = r"(?:\s+e\s+(?P<{}>\d\d\b|meia\b|" + _NOME_NUMERO + r")(?:\s+minutos?\b)?)"
_PERIODO = r"\s+d[ae]\s+(?P<{}>manha|tarde|noite|madrugada)"
_HORA = re.compile(
    r"(?<!\bpara )(?<!\bpra )(?<! e )\b(?:as\s+)?(?P<falta>cinco|dez|quinze|vinte|5|10|15|20)(?:\s+minutos)?\s+(?:(?:para\s+as|pras|pra\s+as)|(?:para\s+a|pra)(?=\s+uma\s+d[ae]\s+(?:manha|tarde|madrugada)))\s+(?P<h5>\d{1,2}|" + _NOME_HORA + ")(?:" + _PERIODO.format("p5") + r")?\b|"
    r"\b(?:la\s+)?(?P<antes>as|a|ao|pelas)\s+(?P<h1>\d{1,2}|" + _NOME_HORA + r")(?:(?::|h)(?P<m1>\d{2})|(?:\s*(?:horas?|h)\b)?" + _MINUTOS.format("e1") + r")?(?P<horas>\s*(?:horas?|h))?(?:\s+em\s+ponto)?"
    + "(?:" + _PERIODO.format("p1") + r")?\b"
    r"|\b(?P<h2>\d{1,2})(?::(?P<m2>\d{2})|h(?P<m3>\d{2})?|\s+horas?)" + _MINUTOS.format("e2") + "?(?:" + _PERIODO.format("p2") + r")?\b"
    r"|(?<!\bdia )(?<!\bdas )(?<! e )\b(?P<h3>\d{1,2}|" + _NOME_HORA + ")" + _MINUTOS.format("e3") + "?" + _PERIODO.format("p3") + r"\b"
    r"|(?<!\bdas )(?<! e )\b(?P<h4>sete|oito|nove|dez|onze)\s+e\s+(?P<e4>meia)\b"
    r"|\b(?:(?:ao\s+)?(?P<meio>meio[- ]dia)|(?:a\s+)?(?P<zero>meia[- ]noite))\b" + _MINUTOS.format("e5") + "?"
)
# o que sobra na frase e mostra que a hora ou o dia não foi entendido por inteiro
_FALTOU_HORA = re.compile(
    r"\b(?:d?as|pelas|pras)\s+(?:\d{1,2}\b|" + _NOME_HORA + r")|\b(?:zero|" + _NOME_HORA + r")\s+horas?\b|\b(?!vinte)" + _NOME_HORA + r"\s+e\s+(?:meia\b|" + _NOME_NUMERO + ")"
    r"|\bmenos\s+" + _QUANTO + r"|\ba\s+uma\s*(?:$|(?:de|para|pra|que)\b)|\b(?:ate|entre)\s{2,}"
)
_FALTOU_PERIODO = re.compile(r"\b(?:a|de|pela|essa|esta|nessa|nesta|(?:parte|comeco|inicio|fim|final)\s+da)\s+(?:tarde|noite|madrugada)\b")
_FALTOU_DIA = re.compile(r"\b(?:semanas?|mes|meses|ano|dias?|tod[ao]s?|cada|feriado|natal|vespera|" + "|".join(DIAS + [m.replace("ç", "c") for m in MESES]) + r")\b")


def _numero(t):
    return int(t) if t.isdigit() else sum(_EXTENSO[p] for p in re.split(r"\s+e\s+", t))


def _horarios(texto, n):
    """Horários da frase. Deixa de fora o que só parece um: "as duas crianças", "a três amigos"."""
    for m in _HORA.finditer(n):
        h, crase = m["h1"], m["antes"] and texto[m.start("antes")] in "àÀ"
        if h and not h.isdigit() and not (m["p1"] or m["e1"] or m["horas"]):
            if m["antes"] in ("a", "ao") and not crase:
                continue
            if m["antes"] == "as" and not crase and not re.match(r"\s*(?:$|[,.;!?]|(?:de|para|pra|que|hoje|amanha|todos?)\b)", n[m.end():]):
                continue
        yield m


def interpretar_quando(texto, agora):
    """Devolve (data, diário?, texto restante) ou None se não houver um horário claro."""
    n = sem_acento(texto)
    cortes = []

    def achar(padrao):
        m = re.search(padrao, n)
        if m:
            cortes.append(m.span())
        return m

    def restante():
        saida = list(texto)
        for a, b in cortes:
            saida[a:b] = [" "] * (b - a)
        return re.sub(r"\s+", " ", "".join(saida)).strip(" ,.;!?")

    diario = bool(achar(r"\b(?:todos\s+os\s+dias|todo\s+(?:santo\s+)?dia|diariamente)\b"))

    m = achar(r"\b(?:em|daqui\s+a?|dentro\s+de)\s+(?:meia\s+hora|(" + _QUANTO + r")\s+(minutos?|min|horas?|segundos?)(?:\s+e\s+(meia|(?<=hora e )" + _QUANTO + r"|(?<=horas e )" + _QUANTO + r")(?:\s+minutos?)?)?)\b")
    if m:
        if m[1] is None:
            delta = timedelta(minutes=30)
        else:
            unidade = {"m": "minutes", "h": "hours", "s": "seconds"}[m[2][0]]
            delta = timedelta(**{unidade: _numero(m[1])})
            if m[3] == "meia":
                delta += timedelta(minutes=30) if unidade == "hours" else timedelta(seconds=30)
            elif m[3]:
                delta += timedelta(minutes=_numero(m[3]))
        return agora + delta, diario, restante()

    dia, tem_dia = agora.date(), True
    if achar(r"\bdepois\s+de\s+amanha\b"):
        dia += timedelta(days=2)
    elif achar(r"\bamanha\b"):
        dia += timedelta(days=1)
    elif achar(r"\bhoje\b"):
        pass
    elif m := achar(r"\b(?:n[ao]\s+)?(?:proxim[ao]\s+)?(" + "|".join(DIAS) + r")(?:[- ]feira)?\b"):
        dia += timedelta(days=(DIAS.index(m[1]) - dia.weekday()) % 7 or 7)
    elif m := achar(r"\b(?:no\s+)?dia\s+(\d{1,2})\b"):
        alvo = dia.replace(day=1)
        for _ in range(13):
            try:
                candidato = alvo.replace(day=int(m[1]))
            except ValueError:
                candidato = None
            if candidato and candidato >= dia:
                dia = candidato
                break
            alvo = (alvo + timedelta(days=32)).replace(day=1)
        else:
            return None
    else:
        tem_dia = False

    horas = list(_horarios(texto, n))
    if len(horas) > 1 or (not horas and not tem_dia):
        return None
    m, h, minuto, por_extenso, periodo = horas[0] if horas else None, 9, 0, False, None  # dia sem horário: 9h, e a resposta diz isso em voz alta
    if m:
        cortes.append(m.span())
        bruto = next((m[g] for g in ("m1", "m2", "m3", "e1", "e2", "e3", "e4", "e5") if m[g]), "0")
        minuto = 30 if bruto == "meia" else _numero(bruto)
        if minuto < 10 and minuto != 5 and bruto in _EXTENSO and "minuto" not in m[0]:
            return None  # "entre as sete e nove" não é 7h09
        if m["meio"]:
            h = 12
        elif m["zero"]:
            h = 0
            if tem_dia:
                dia += timedelta(days=1)
        else:
            nome, periodo = m["h1"] or m["h2"] or m["h3"] or m["h4"] or m["h5"], m["p1"] or m["p2"] or m["p3"] or m["p5"]
            h, por_extenso = _numero(nome), not nome.isdigit()
            if periodo == "noite" and (h < 6 or h == 12) or periodo in ("manha", "madrugada") and h > 11 or por_extenso and not periodo and h < 7:
                return None  # "às duas" e "12 da noite" deixam dúvida
            if periodo in ("tarde", "noite") and h < 12:
                h += 12
        if h > 23 or minuto > 59 or re.search(r"\b(?:5|10|15|20|25|cinco|dez|quinze|vinte)(?:\s+minutos)?\s+(?:para(?:\s+[ao]s?)?|pr[ao]s?)\s+$", n[:m.start()]):  # "vinte e cinco para as oito", "dez pro meio-dia"
            return None
        if m["falta"]:  # "quinze para as oito"
            h, minuto = divmod(h * 60 - _numero(m["falta"]), 60)
    achar(r"\b(?:de|pela)\s+manha\b")
    sobra = sem_acento("".join(" " if any(a <= i < b for a, b in cortes) else c for i, c in enumerate(texto)))
    if (por_extenso or not periodo and h < 12 and not (m and m["zero"])) and _FALTOU_PERIODO.search(sobra):
        return None  # "amanhã à noite às 8"
    if (not m or por_extenso) and _FALTOU_HORA.search(sobra) or por_extenso and _FALTOU_DIA.search(sobra):
        return None  # na dúvida, quem entende é a IA: nunca marcar a hora errada

    quando = datetime(dia.year, dia.month, dia.day, h, minuto)
    if quando <= agora:
        if (tem_dia or por_extenso and not periodo) and not diario:
            return None  # "às oito", dito às três da tarde, pode ser hoje à noite
        quando += timedelta(days=1)
    return quando, diario, restante()


def falar_data(quando, agora):
    dias = (quando.date() - agora.date()).days
    if dias in (0, 1):
        dia = ["hoje", "amanhã"][dias]
    elif dias < 7:
        dia = NOMES_DIAS[quando.weekday()]
    else:
        dia = f"dia {quando.day} de {MESES[quando.month - 1]}"
    return f"{dia} às {quando:%H:%M}"


_LEMBRETE = re.compile(
    r"^(?:por favor\s+)?(?:(?:cri[ae]r?|colo(?:c[ae]r?|que)|adicion[ae]r?|faz(?:er)?|bot[ae])\s+(?:um\s+)?lembrete"
    r"|me\s+lembr[ae]r?|lembr[ae]-me|me\s+avis[ae]r?|avise-me|lembrete)\b[\s:]*"
)


def _lembrete(texto, n, agora):
    m = _LEMBRETE.match(n)
    if not m:
        return None
    lido = interpretar_quando(texto[m.end():], agora)
    if not lido:
        return None
    quando, diario, resto = lido
    for _ in range(2):
        resto = re.sub(r"^(?:de|para|pra|que|sobre|do|da)\s+", "", resto, flags=re.I)
    resto = resto or "Lembrete"
    dados.criar_lembrete(resto, quando, diario)
    if diario:
        return f"Combinado: todo dia às {quando:%H:%M}, {resto}."
    return f"Combinado: {falar_data(quando, agora)}, {resto}."


def achar_por_nome(lista, nome, campo="texto"):
    """Item cujo texto é igual, contém ou se parece com o nome falado."""
    alvo = sem_acento(nome).strip()
    itens = [(sem_acento(i[campo]), i) for i in lista]
    return (next((i for n, i in itens if n == alvo), None)
            or next((i for n, i in itens if alvo and (alvo in n or n in alvo)), None)
            or next((i for n, i in itens if difflib.SequenceMatcher(None, n, alvo).ratio() > 0.75), None))


def pendentes():
    return [t for t in dados.ler("tarefas") if not t["feita"]]


def verificar_pc():
    saude.verificar()
    servicos.mostrar("painel", secao="pc")
    return "Abri a verificação do PC. Já estou olhando tudo."


def executar_rotina(rotina, agora=None):
    """Roda os passos em ordem. Rotinas não chamam outras rotinas nem a IA."""
    respostas, falhas = [], []
    for passo in rotina["passos"]:
        parada.conferir()
        try:
            r = executar(passo, agora, em_rotina=True)
        except Exception:
            logging.exception("rotina")
            r = None
        (respostas if r else falhas).append(r or passo)
    texto = " ".join(respostas) or "Nada foi feito."
    return texto + (f" Não entendi: {'; '.join(falhas)}." if falhas else "")


def _organizar(texto, n, casa, agora, em_rotina):
    """Tarefas, hábitos, timers, rotinas, cartões e seções do painel."""
    parte = lambda m, g=1: texto[m.start(g):m.end(g)].strip(" ,:")

    if casa(r"(?:muito )?obrigad[oa](?: (?:kon|con|com))?|valeu|brigad[oa]"):
        return "De nada!"
    if casa(r"par[ae]|parar|cancel[ae]r?|deixa(?: pra la| quieto)?|esquec[ea]|nada(?: nao)?|cala a boca|silencio|quieto|chega"):
        return "Tudo bem."
    if casa(r"(?:encerr[ae]r?|fech[ae]r?|deslig[ae]r?|sair)(?: d?o)? (?:(?:kon|con|com)|assistente(?: (?:kon|con|com))?)"):
        servicos.mostrar("painel", secao="ajustes")
        return "O botão Encerrar o Kon está no fim desta página."
    if casa(r"(?:tudo bem|tudo bom|como vai|como voce esta)(?: (?:kon|con|com))?"):
        return "Tudo ótimo por aqui. O que você precisa?"

    if casa(r"(?:(?:(?:oi|ola|ei)[\s,]*)?(?:voce )?(?:esta|ta) (?:ai|me ouvindo)|(?:oi|ola|ei)(?: (?:kon|con|com))?|bom dia|boa tarde|boa noite)(?: (?:kon|con|com))?"):
        nome = dados.ler("config").get("nome")
        saudacao = {"bom": "Bom dia", "boa": "Boa tarde" if "tarde" in n else "Boa noite"}.get(n.split()[0], "Oi")
        return f"{saudacao}, {nome}." if nome else f"{saudacao}! Estou aqui."

    if m := casa(r"(?:adicion[ae]r?|cri[ae]r?|anot[ae]r?|coloc[ae]r?|coloque|bot[ae]r?)(?: a| uma)?(?: nova)? tarefa(?: de)?[:,]? (.+)|nova tarefa[:,]? (.+)"):
        item = parte(m, 1 if m[1] else 2)
        dados.adicionar("tarefas", {"texto": item, "feita": ""})
        servicos.mostrar("tarefas")
        return f"Tarefa anotada: {item}."
    if m := casa(r"(?:adicion[ae]r?|coloc[ae]r?|coloque|bot[ae]r?|anot[ae]r?|poe)(?: ai| aqui)? n[ao]s? (?:minhas? )?(?:lista de tarefas|tarefas)[:,]?(?: que)?(?: eu)?(?: (?:preciso|tenho que|tenho de|devo))? (.+)"
                 r"|anot[ae]r?(?: ai| aqui)?[:,]?(?: que)?(?: eu)?(?: (?:preciso|tenho que|tenho de|devo))? (.+?)[,.]? (?:e )?(?:poe|coloc[ae]|coloque|bot[ae]|adicion[ae])(?: isso)? n[ao]s? (?:minhas? )?(?:lista de tarefas|tarefas)"):
        item = parte(m, 1 if m[1] else 2)
        dados.adicionar("tarefas", {"texto": item, "feita": ""})
        servicos.mostrar("tarefas")
        return f"Tarefa anotada: {item}."
    if m := casa(r"anot[ae]r? (?:ai|aqui)[:,]?(?: que)?(?: eu)?(?: (?:preciso|tenho que|tenho de|devo))? (.+)|(?:adicion[ae]r?|coloc[ae]r?|coloque|bot[ae]r?|anot[ae]r?|poe) (.+?) n[ao]s? (?:minhas? )?(?:lista de tarefas|tarefas|lista)"):
        item = parte(m, 1 if m[1] else 2)
        dados.adicionar("tarefas", {"texto": item, "feita": ""})
        servicos.mostrar("tarefas")
        return f"Tarefa anotada: {item}."
    if m := casa(r"(?:apag[ae]r?|remov[ae]r?|remover|tir[ae]r?|exclu[ia]r?|cancel[ae]r?)(?: a| o)? (tarefa|lembrete|habito)(?: d[eao])? (.+)"):
        lista = {"tarefa": "tarefas", "lembrete": "lembretes", "habito": "habitos"}[m[1]]
        item = achar_por_nome(pendentes() if lista == "tarefas" else dados.ler(lista), parte(m, 2))
        if not item:
            return f"Não achei {parte(m, 2)} em {SECOES_NOMES[lista]}."
        dados.remover(lista, item["id"])
        return f"Apaguei de {SECOES_NOMES[lista]}: {item['texto']}."
    if casa(r"(?:apag[ae]r?|remov[ae]r?|remover|cancel[ae]r?)(?: o| os| todos os)?(?: meus?)? lembretes?"):
        lista = dados.ler("lembretes")
        if len(lista) == 1:
            dados.remover("lembretes", lista[0]["id"])
            return f"Lembrete cancelado: {lista[0]['texto']}."
        servicos.mostrar("painel", secao="lembretes")
        return "Abri seus lembretes. Toque no X do que quiser apagar." if lista else "Você não tem lembretes."
    if casa(r"(?:quais (?:sao )?(?:os )?)?meus habitos|(?:listar?|mostr[ae]r?|quais|ver) (?:os )?(?:meus )?habitos"):
        servicos.mostrar("painel", secao="habitos")
        faltam = [h["texto"] for h in dados.ler("habitos") if agora.date().isoformat() not in h["dias"]]
        return "Falta hoje: " + "; ".join(faltam[:5]) + "." if faltam else "Tudo em dia com os hábitos."

    if casa(r"(?:quais (?:sao )?(?:as )?)?minhas tarefas|(?:listar?|mostr[ae]r?|quais|ver|abr[ae]r?|abrir) (?:as )?(?:minhas )?tarefas|o que (?:eu )?tenho (?:pra|para) fazer(?: hoje)?"):
        lista = pendentes()
        servicos.mostrar("tarefas")
        if not lista:
            return "Você não tem tarefas pendentes."
        return f"Você tem {len(lista)} {'tarefa' if len(lista) == 1 else 'tarefas'}: " + "; ".join(t["texto"] for t in lista[:5]) + "."
    if m := casa(r"(?:conclu[ia]r?|termin(?:ei|ar)|complet(?:ei|ar|e)|fiz|marc(?:ar|a|que))(?: a| o)?(?: meu)?(?: tarefa| habito)?(?: de)? (.+?)(?: como (?:feita|concluida|pronta))?"):
        item = achar_por_nome(pendentes(), parte(m))
        if item:
            dados.marcar_tarefa(item["id"], True)
            servicos.mostrar("tarefas")
            return f"Feito: {item['texto']}. Mais dez pontos."
        habito = achar_por_nome(dados.ler("habitos"), parte(m))
        if habito:
            dados.marcar_habito(habito["id"], True, agora.date())
            return f"Hábito marcado hoje: {habito['texto']}."
        if "tarefa" in n:
            return f"Não achei a tarefa {parte(m)}."
    if m := casa(r"(?:adicion[ae]r?|cri[ae]r?)(?: o| um)?(?: novo)? habito(?: de)?[:,]? (.+)|novo habito[:,]? (.+)"):
        item = parte(m, 1 if m[1] else 2)
        dados.adicionar("habitos", {"texto": item, "dias": []})
        servicos.mostrar("painel", secao="habitos")
        return f"Hábito criado: {item}."

    if m := casa(r"(?:(?:cri[ae]r?|coloc[ae]r?|coloque|inici[ae]r?|come[cq]\w+|lig[ae]r?|bot[ae]r?|faz)(?: um| o)? )?(?:timer|temporizador|cronometro)(?: de| para| por)? " + _NUM + r" (segundos?|minutos?|min|horas?)(?: e (meia|" + _NUM[1:-1] + r")(?: minutos?| segundos?)?)?(?: (?:para|pra) (.+))?"):
        base = {"s": 1, "m": 60, "h": 3600}[m[2][0]]
        extra = 0 if not m[3] else base / 2 if m[3] == "meia" else _numero(m[3]) * base / 60
        total = int(_numero(m[1]) * base + extra)
        if not 1 <= total <= 86400:
            return "O timer pode ter de 1 segundo a 24 horas."
        nome = parte(m, 4) if m[4] else ""
        dados.criar_timer(total, nome)
        servicos.mostrar("timer")
        return f"Timer de {_numero(m[1])} {m[2] if m[2] != 'min' else 'minutos'}{' e ' + m[3] if m[3] else ''} iniciado{', para ' + nome if nome else ''}."
    if m := casa(r"(?:cri[ae]r? |coloc[ae]r? |coloque |inici[ae]r? |bot[ae]r? )?(?:um )?(?:timer|temporizador|cronometro)(?: de| para)? meia hora|(?:cont[ae]r?|cronometr[ae]r?) (meia hora|" + _NUM[1:-1] + r")(?: (segundos?|minutos?|min|horas?))?"):
        if not m[1] or m[1] == "meia hora":
            total, nome = 1800, "meia hora"
        elif m[2]:
            total, nome = _numero(m[1]) * {"s": 1, "m": 60, "h": 3600}[m[2][0]], f"{_numero(m[1])} {m[2]}"
        else:
            total = 0
        if 1 <= total <= 86400:
            dados.criar_timer(total, "")
            servicos.mostrar("timer")
            return f"Timer de {nome} iniciado."
    if casa(r"quanto (?:tempo )?falta(?: (?:no|do|pro|para o|pra) (?:timer|temporizador)(?: acabar)?)?"):
        lista = sorted(dados.ler("timers"), key=lambda t: t["fim"])
        if not lista:
            return "Não há timer ligado."
        servicos.mostrar("timer")
        falta = max(0, round((datetime.fromisoformat(lista[0]["fim"]) - datetime.now()).total_seconds()))
        return f"Faltam {falta // 60} minutos e {falta % 60} segundos." if falta >= 60 else f"Faltam {falta} segundos."
    if casa(r"(?:cancel[ae]r?|par[ae]r?|desliga?r?)(?: o| os)? (?:timers?|temporizador|cronometro)"):
        lista = dados.ler("timers")
        for t in lista:
            dados.remover("timers", t["id"])
        return "Timer cancelado." if lista else "Não há timer ligado."

    if m := casa(r"(?:como (?:esta|ta|vai|fica)(?: estar| ficar)? o (?:tempo|clima)|(?:me (?:diga|fale|mostr[ae]) )?(?:o |a )?(?:clima|tempo|previsao(?: do tempo)?)|vai chover|(?:qual (?:e )?a |a )?temperatura)(?P<d1> hoje| agora| (?:para |pra )?amanha)?(?: (?:em|no|na) (?P<c>.+?))?(?P<d2> hoje| agora| (?:para |pra )?amanha)?"):
        amanha = "amanha" in (m["d1"] or "") + (m["d2"] or "")
        c = servicos.clima(parte(m, "c") if m["c"] else None, amanha)
        if not c:
            return "De qual cidade? Diga, por exemplo, clima em Vitória. Eu guardo para as próximas vezes."
        servicos.mostrar("clima", clima=c)
        return servicos.falar_clima(c)
    if (m := re.search(r"\b(?:sobre|de|da|do|em) (" + "|".join(servicos.TEMAS) + r")\b", n)) and _quer_noticias(n[:m.start()] + n[m.end():]):
        lista = servicos.noticias(m[1])
        servicos.mostrar("noticias", noticias=lista)
        return f"Separei {len(lista)} notícias de {parte(m)}."
    if _quer_noticias(n) or casa(r"(?:(?:me )?(?:diga|fal[ae]|mostr[ae]|le[ia]*|quais (?:sao )?|resum[ao]|da)\s*(?:me )?)?(?:(?:as |um )?(?:principais |ultimas )?(?:noticias|manchetes)|(?:o )?resumo(?: das noticias| do dia)?)(?: de hoje| do dia| hoje)?|o que (?:esta|ta) acontecendo(?: no (?:brasil|mundo))?"):
        lista = servicos.noticias()
        servicos.mostrar("noticias", noticias=lista)
        return f"Separei {len(lista)} notícias."

    if casa(r"(?:to(?:c[ae]r?|que)|coloc[ae]r?|coloque|bot[ae]r?)(?: a)?(?: minha)?(?: musica)? (?:preferida|favorita)"):
        preferida = dados.ler("config").get("preferida")
        return servicos.tocar(preferida) if preferida else "Ainda não sei qual é a sua preferida. Escreva em Configurações."
    if m := casa(r"(?:to(?:c[ae]r?|que)|coloc[ae]r?|coloque|bot[ae]r?|quero ouvir)(?: (?:a musica|uma musica d[aeo]|musica d[aeo]|um som d[aeo]))? (.+?)(?: (?:no|pelo) youtube| (?:pra|para) (?:tocar|mim))?"):
        nome = sem_acento(parte(m))
        if nome in ("musica", "uma musica", "ai", "alguma coisa", "qualquer coisa", "qualquer musica", "um som"):
            preferida = dados.ler("config").get("preferida")
            if servicos.musica and not servicos.musica["tocando"]:
                return acoes.midia("pausar", "tocar")
            return servicos.tocar(preferida) if preferida else "Qual música? Diga, por exemplo, toca Djavan."
        if nome in ("spotify", "o spotify", "youtube", "o youtube"):
            return acoes.abrir(nome)
        if n.startswith(("toc", "toq", "quero ouvir")) or "musica" in n or "som d" in n or n.endswith(("youtube", "tocar")):
            return servicos.tocar(parte(m))

    if casa(r"(?:o )?(?:meu |minha )?(?:pc|computador|notebook|maquina) (?:esta|ta|anda)(?: muito| bem)? (?:lento|lenta|travando|devagar)\b.*|(?:verifi(?:car?|que)|analis[ae]r?|che(?:car?|que)|olh[ae]r?|examin[ae]r?)(?: ai)?(?: o| a)?(?: meu| minha)? (?:pc|computador|notebook|maquina)(?: (?:pra|para) mim)?"):
        return verificar_pc()
    if casa(r"(?:grav[ae]r?|filmar?)(?: a| minha)? tela"):
        saude.abrir("gravar")
        return "Abri o gravador do Windows. Escolha a área e clique em Iniciar."

    moeda = r"(dolar(?:es)?|euros?|libras?|bitcoins?|ethereum|pesos? argentinos?)"
    if m := casa(r"(?:quanto (?:esta|ta|custa|vale|e)|(?:qual (?:e )?)?(?:a |o )?(?:cotacao|preco|valor)(?: atual)?)? ?(?:d?[oa] )?" + moeda + r"(?: hoje| agora)?"):
        return extras.cotacao(_moeda(m[1]))
    if m := casa(r"(?:(?:quanto (?:e|da|sao|vale|valem)|convert[ae]r?) )?(\d+(?:[.,]\d+)?) " + moeda + r"(?: (?:em|para|pra) rea(?:l|is))?"):
        return extras.cotacao(_moeda(m[2]), float(m[1].replace(",", ".")))
    if m := re.fullmatch(r"(?:(?:quanto (?:e|da|sao|fica)|calcul[ae]r?|conta) )?(.+)", n):
        if r := extras.conta(m[1]):
            return r
    idiomas = "|".join(extras.IDIOMAS)
    if m := casa(r"traduz(?:a|ir)? (?:para|pra|pro|para o|em) (" + idiomas + r")[:,]? (.+)|traduz(?:a|ir)? (.+?) (?:para|pra|pro|para o|em) (" + idiomas + r")|como (?:se )?(?:diz|fala) (.+?) em (" + idiomas + ")"):
        g = next(g for g in (2, 3, 5) if m[g])
        return extras.traduzir(parte(m, g).strip("\"“”"), m[1] or m[4] or m[6])
    if casa(r"abr[aei]r?(?: o)?(?: meu)? ultimo (?:download|arquivo baixado)|abr[aei]r? o que eu baixei"):
        return extras.ultimo_download()
    if m := casa(r"(?:procur[ae]r?|ach[ae]r?|encontr[ae]r?|bus(?:c[ae]r?|que)|cade)(?: o| a| os| as)?(?: meus?| minhas?)? (?:arquivos?|documentos?|planilhas?|pdfs?|fotos?)(?: d[aeo]| chamad[ao]| com nome)? (.+)"):
        return extras.procurar_arquivo(parte(m))
    if casa(r"o que (?:foi que )?(?:eu )?(?:copiei|tenho copiado)|(?:qual (?:foi )?)?(?:o )?ultimo (?:texto )?copiado"):
        if not dados.ler("config").get("copiados"):
            servicos.mostrar("painel", secao="copiados")
            return "Ligue a opção de guardar os textos copiados nesta página."
        return "O último texto copiado foi: " + servicos.copiados[0]["texto"][:300] if servicos.copiados else "Você ainda não copiou nenhum texto."
    if m := casa(r"(?:(?:inici[ae]r?|ativ[ae]r?|lig[ae]r?|come[cq]\w+) )?(?:o )?(?:modo )?(?:de )?(?:foco|pomodoro)(?: (?:de|por))?(?: " + _NUM + r"(?: minutos?| min)?)?"):
        minutos = min(240, max(1, _numero(m[1]) if m[1] else 25))
        dados.criar_timer(minutos * 60, "foco")
        servicos.mostrar("timer")
        return f"Foco de {minutos} minutos. Bom trabalho!"
    if casa(r"(?:(?:eu )?tenho|tem|chegou|chegaram)(?: algum)? (?:e-?mails?|email)(?: novos?)?|(?:le[ia]?|ler|ver|mostr[ae]r?|quais (?:sao )?)(?: os)?(?: meus)? (?:ultimos )?e-?mails?(?: novos?)?|meus e-?mails?(?: novos?)?|e-?mails? novos?"):
        return extras.falar_emails()

    if m := casa(r"(?:cri[ae]r?|ger[ae]r?|faz(?:er)?|faca|desenh[ae]r?)(?: (?:para|pra) mim)?(?: uma?)? (?:imagem|desenho|ilustracao|figura)(?: de| d[ao]| com)? (.+)"):
        return conexoes.criar_imagem(parte(m))
    if m := casa(r"baix(?:a|e|ar)(?: para mim| pra mim)?(?: o| a| esse| este| essa| esta)?(?: (video|audio|som|musica))?(?: d[eoa]| em)?:? (https?://\S+)"):
        return conexoes.baixar_video(parte(m, 2), m[1] in ("audio", "som", "musica"))
    if casa(r"(?:(?:eu )?tenho|tem|chegou|chegaram)(?: alguma)? (?:mensage(?:m|ns)|whatsapp)(?: novas?)?(?: no whatsapp)?|(?:le[ia]?|ler|ver|mostr[ae]r?)(?: as)?(?: minhas)?(?: ultimas)? mensagens(?: novas)?(?: do whatsapp)?"):
        return conexoes.falar_mensagens()
    if m := casa(r"respond[ae]r?(?: para| pra)?(?: o| a| ao)? (.+?) (?:dizendo|falando)(?: que)? (.+)"):
        return acoes.whatsapp(parte(m, 1), parte(m, 2))
    if casa(r"tranc(?:a|ar|que)(?: o)? (?:(?:kon|con|com)|assistente|aplicativo)"):
        return conexoes.trancar()
    contas = conexoes.ligadas()
    if "casa" in contas and casa(r"(?:lig(?:a|ar|ue)|deslig(?:a|ar|ue)|acend[ae]r?|apag(?:a|ar|ue)) (?:a |o |as |os )?(?:luz(?:es)?|lampadas?|abajur|ventilador|ar[- ]condicionado|tv|televisao|tomadas?)\b.*"):
        return conexoes.casa(texto)
    if "notion" in contas and (m := casa(r"anot(?:a|ar|e) no notion(?: que)?:? (.+)")):
        return conexoes.notion_anotar(parte(m))
    if "github" in contas and casa(r"(?:o que (?:eu )?tenho no|(?:minhas )?(?:issues|pendencias|novidades)(?: abertas)? (?:no|do)) github"):
        return conexoes.falar_github()
    if "zapier" in contas and (m := casa(r"(?:dispar|execut|rod|acion)\w+(?: o)? zap (.+)")):
        return conexoes.zapier(parte(m))

    if m := casa(r"(?:guard[ae]r?|anot[ae]|memoriz[ae]r?|lembr[ae]-se)(?: na memoria)?(?: de)? que (.+)"):
        dados.adicionar("memorias", {"texto": parte(m)})
        return "Guardado na memória."

    if not em_rotina:
        if m := casa(r"(?:(?:inici[ae]r?|rod[ae]r?|execut[ae]r?|ativ[ae]r?|come[cq]\w+)(?: a)? )?(?:rotina )?(.+)"):
            nome = sem_acento(parte(m))
            rotina = next((r for r in dados.ler("rotinas") if sem_acento(r["nome"]) in (nome, n)), None)
            if rotina:
                return executar_rotina(rotina, agora)

    if m := casa(r"(?:abr[aei]r?|mostr[ae]r?|ir para|va para)(?: o| a| os| as)?(?: meus?| minhas?)? (" + "|".join(SECOES) + ")"):
        servicos.mostrar("painel", secao=SECOES[m[1]])
        return "Aqui está."
    if casa(r"(?:ativ[ae]r?|lig[ae]r?|entr[ae]r?(?: n?o)?|inici[ae]r?)?(?: o)? ?modo (?:jarvis|(?:kon|con|com)|j\.?a\.?r\.?v\.?i\.?s|sexta[- ]feira)"):
        servicos.mostrar("painel", secao="modo")
        return "Modo Kon ativado. Estou ouvindo."
    return None


def _moeda(palavra):
    if palavra.startswith("peso"):
        return "peso argentino"
    return "dolar" if palavra.startswith("dolar") else palavra if palavra in extras.MOEDAS else palavra[:-1]


SECOES_NOMES = {"tarefas": "tarefas", "lembretes": "lembretes", "habitos": "hábitos"}
SECOES = {"painel": "inicio", "inicio": "inicio", "conversa": "conversa", "conversas": "conversa", "memoria": "memoria", "tarefas": "tarefas",
          "lembretes": "lembretes", "habitos": "habitos", "timers": "timers", "copiados": "copiados", "rotinas": "rotinas", "funcoes": "funcoes", "conexoes": "conexoes", "celular": "conexoes", "gaveta": "copiados", "meu kon": "robo", "personalizar": "robo",
          "ajustes": "ajustes", "configuracoes do kon": "ajustes"}


# Palavras que cabem num pedido simples de notícias. Com qualquer outra ("notícias falsas", "notícias da Maria"), quem responde é a IA.
_PEDE_NOTICIAS = set("""
    noticia noticias manchete manchetes principal principais ultima ultimas importante importantes relevante relevantes destaque destaques recente recentes nova novas mais
    me mim nos pra para por favor gentileza e a as o os um uma umas de da do das dos no na em que qual quais sao tem teve ai aqui la agora hoje dia manha tarde noite
    ja so ver veja saber ouvir escutar ler le leia quero queria gostaria pode poderia consegue voce mostra mostre mostrar diga diz dizer fala fale falar pega pegue pegar
    dar traz traga trazer busca busque buscar procura procure procurar passa passe passar conta conte contar abre abra abrir apresenta apresente apresentar resume resuma
    resumir resumo manda mande lista liste listar separa separe coloca coloque bota atualiza atualize brasil mundo g1 jornal oi ola bom boa ok entao
""".split())


def _quer_noticias(n):
    palavras = re.findall(r"\w+", n)
    if not {"noticia", "noticias", "manchete", "manchetes"} & set(palavras) or palavras[0] in ("para", "nao"):  # "para as notícias" é para parar
        return False
    estranhas = [i for i, p in enumerate(palavras) if p not in _PEDE_NOTICIAS]
    # a escuta às vezes erra o começo: "me dê as notícias de hoje" chega como "mideias notícias de hoje"
    return not estranhas or estranhas == [0] and bool(re.search(r"noticias.* (?:de hoje|do dia)\b", n)) and not re.match(r"par|cheg|fech|pul|cal|cancel|tir|apag", n)


def executar(texto, agora=None, em_rotina=False):
    """Tenta resolver localmente. Devolve a resposta falada ou None."""
    agora = agora or datetime.now()
    texto = re.sub(r"^\s*(?:(?:e+\s*a[ií]|ei|ok|oi|olá)[\s,]+)?(?:(?:kon|con)\b[\s,.:!]*|com\s*[,.:!]+\s*)", "", texto, flags=re.I)
    texto = texto.strip().rstrip(".!?").strip() or "oi"  # só chamou pelo nome
    n = sem_acento(texto)
    if re.search(r"\bo que (?:significa|e|quer dizer)$", n):
        return None  # pergunta sobre a frase, não uma ordem

    def casa(padrao):
        return re.fullmatch(padrao, n)

    if not em_rotina:  # os nomes que a pessoa escolheu vêm antes dos comandos prontos
        rotina = next((r for r in dados.ler("rotinas") if sem_acento(r["nome"]).strip() == n), None)
        if rotina:
            return executar_rotina(rotina, agora)

    if casa(r"(?:me diga |diga )?(?:que horas sao|que hora e|as horas)(?: agora)?"):
        servicos.mostrar("relogio")
        return f"São {agora:%H:%M}."
    if casa(r"(?:que dia e hoje|qual (?:e )?a data(?: de hoje)?|que dia e|data de hoje)"):
        servicos.mostrar("relogio")
        return f"Hoje é {NOMES_DIAS[agora.weekday()]}, {agora.day} de {MESES[agora.month - 1]} de {agora.year}."

    r = _lembrete(texto, n, agora)
    if r:
        return r
    if casa(r"(?:quais (?:sao )?(?:os )?)?meus lembretes|(?:listar?|mostrar?|quais) (?:os )?(?:meus )?lembretes"):
        itens = sorted(dados.ler("lembretes"), key=lambda i: i["quando"])
        if not itens:
            return "Você não tem lembretes."
        return "\n".join(
            f"{'Todo dia às ' + i['quando'][11:16] if i['diario'] else falar_data(datetime.fromisoformat(i['quando']), agora).capitalize()}: {i['texto']}"
            for i in itens
        )

    if m := casa(r"(?:colo(?:c[ae]r?|que)|bot[ae]r?|defin[ae]|definir|ajust[ae]r?|deix[ae]r?|pôr|abaix[aeo]r?|baix[ae]r?|diminu[ia]r?|reduz[ai]r?|aument[ae]r?|sob[ae]|subir)?\s*(?:a?o )?(volume|brilho)(?: da tela| do som)? (?:em |para |pra |no |a )?(?:o )?(" + _NUM[1:-1] + r"|maximo|minimo|zero)(?: ?%| por cento)?"):
        valor = {"maximo": 100, "minimo": 5 if m[1] == "brilho" else 0, "zero": 0}.get(m[2])
        valor = _numero(m[2]) if valor is None else valor
        return acoes.volume("definir", valor) if m[1] == "volume" else acoes.brilho(valor)
    if casa(r"(?:aument[ae]r?|sob[ae]|subir)(?: (?:um pouco|mais))?(?: o)? (?:volume|som)(?: (?:um pouco|um pouquinho|mais))?"):
        return acoes.volume("aumentar")
    if casa(r"(?:diminu[ia]r?|abaix[aeo]r?|baix[ae]r?|reduz[ai]r?)(?: (?:um pouco|mais))?(?: a?o)? (?:volume|som)(?: (?:um pouco|um pouquinho|mais))?"):
        return acoes.volume("baixar")
    if casa(r"(?:tir[ae]r?|desativ[ae]r?|deslig[ae]r?) (?:o |do )?mudo|(?:volt[ae]r?|lig[ae]r?|ativ[ae]r?) (?:o )?som|desmut[ae]r?(?: o som)?"):
        return acoes.volume("com_som")
    if casa(r"(?:(?:tir[ae]r?|desativ[ae]r?|deslig[ae]r?) (?:o )?som|(?:ativ[ae]r?|coloc[ae]r?|coloque) (?:o |no )?mudo|mudo|mut[ae]r?|silenciar?|silencie)(?: o (?:som|computador))?"):
        return acoes.volume("mudo")
    if casa(r"(?:paus[ae]r?|par[ae]r?)(?: a| o| de tocar)? ?(?:musica|video|som)?") and n not in ("para", "pare", "parar"):
        return acoes.midia("pausar", "parar")
    if casa(r"(?:continu[ae]r?|retom[ae]r?|despaus[ae]r?)(?: a| o)? (?:musica|video|som)|play|despaus[ae]r?") or (n in ("continua", "continue") and servicos.musica and not servicos.musica["tocando"]):
        return acoes.midia("pausar", "tocar")
    if casa(r"(?:pul[ae]r?|proxima|pass[ae]r?)(?: a| de| ess[ae]| est[ae]| para a proxima)? ?(?:musica|faixa)|proxima|pul[ae]"):
        return acoes.midia("proxima")
    if casa(r"(?:volt[ae]r? (?:a )?)?(?:musica|faixa)(?: anterior)|volt[ae]r? (?:a )?musica"):
        return acoes.midia("anterior")
    if casa(r"(?:tir[ae]r?|faz(?:er)?|faca|captur[ae]r?)(?: um| uma| a)? ?(?:print|captura|screenshot|foto|tela)(?: d[ae] tela)?|print(?: da tela)?"):
        return acoes.print_da_tela()
    if casa(r"(?:bloque(?:ar|ie|ia)|trav[ae]r?)(?: o| a)? (?:computador|pc|tela|notebook)"):
        return acoes.bloquear()

    r = _organizar(texto, n, casa, agora, em_rotina)
    if r:
        return r

    if m := casa(r"(?:pesquis[ae]r?|procur[ae]r?|bus(?:c[ae]r?|que))(?: por)? (.+?) no (google|youtube)"):
        return acoes.pesquisar(texto[m.start(1):m.end(1)], m[2])
    if m := casa(r"(?:pesquis[ae]r?|procur[ae]r?|bus(?:c[ae]r?|que)) no (google|youtube)(?: por)? (.+)"):
        return acoes.pesquisar(texto[m.start(2):m.end(2)], m[1])

    if m := casa(r"(?:abr[aei]r?|abre)(?: para mim)? (.+)"):
        alvo = texto[m.start(1):m.end(1)]
        if re.fullmatch(r"(?:https?://)?[\w-]+(?:\.[\w-]+)+(?:/\S*)?", alvo):
            return acoes.abrir_site(alvo)
        return acoes.abrir(alvo)  # None se não achar: a IA tenta
    return None
