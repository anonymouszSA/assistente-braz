"""Testes: python testes.py. Usa pasta temporária, ações simuladas e uma API falsa."""
import hashlib
import io
import json
import math
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

os.environ["BRAZ_DADOS"] = tempfile.mkdtemp()
import acoes
import atualizar
import cerebro
import comandos
import computador
import conexoes
import dados
import extras
import ferramentas
import ia_local
import janela
import parada
import saude
import servicos

AGORA = datetime(2026, 12, 22, 15, 0)  # terça-feira


# Nenhum teste abre programas ou sites de verdade.
mock.patch("webbrowser.open", side_effect=AssertionError("o teste tentou abrir o navegador")).start()
mock.patch("os.startfile", side_effect=AssertionError("o teste tentou abrir um programa")).start()
cerebro.OLLAMA = Path("Z:/nada.exe")


class Quando(unittest.TestCase):
    def confere(self, frase, data, texto, diario=False):
        dados._gravar("lembretes", [])
        self.assertIsNotNone(comandos.executar(frase, AGORA), frase)
        item = dados.ler("lembretes")[0]
        self.assertEqual((item["quando"][:16], item["texto"], item["diario"]), (data, texto, diario), frase)

    def test_frases(self):
        for caso in [
            ("Me lembre de beber água em 30 minutos", "2026-12-22T15:30", "beber água"),
            ("Kon, me lembra de ligar para a mãe amanhã às 7", "2026-12-23T07:00", "ligar para a mãe"),
            ("me avise daqui a uma hora e meia que o bolo está pronto", "2026-12-22T16:30", "o bolo está pronto"),
            ("crie um lembrete para pagar o boleto na sexta-feira às 10h30", "2026-12-25T10:30", "pagar o boleto"),
            ("me lembre de tomar remédio todos os dias às 8 da noite", "2026-12-22T20:00", "tomar remédio", True),
            ("me lembre da reunião depois de amanhã às 9 e meia", "2026-12-24T09:30", "reunião"),
            ("me lembre de comprar 2 pizzas hoje às 19h", "2026-12-22T19:00", "comprar 2 pizzas"),
            ("me lembre do almoço ao meio-dia", "2026-12-23T12:00", "almoço"),
            ("me lembre do aluguel dia 5 às 8:15", "2027-01-05T08:15", "aluguel"),
            ("coloque um lembrete de esticar em dez minutos", "2026-12-22T15:10", "esticar"),
            ("me lembre de alongar em meia hora", "2026-12-22T15:30", "alongar"),
            # hora por extenso, sem precisar da IA
            ("me lembra amanhã às oito da manhã de tomar o remédio", "2026-12-23T08:00", "tomar o remédio"),
            ("me lembra amanhã às oito de sair", "2026-12-23T08:00", "sair"),
            ("me lembra amanhã de manhã às oito de sair", "2026-12-23T08:00", "sair"),
            ("me lembra de sair amanhã às oito e meia da noite", "2026-12-23T20:30", "sair"),
            ("me lembra amanhã oito e quinze da noite de sair", "2026-12-23T20:15", "sair"),
            ("me lembra amanhã às 8 e quinze de sair", "2026-12-23T08:15", "sair"),
            ("me lembra sexta à uma e meia da tarde do banco", "2026-12-25T13:30", "banco"),
            ("me lembra amanhã às dezoito horas do jogo", "2026-12-23T18:00", "jogo"),
            ("me lembra amanhã às vinte e duas e quarenta e cinco do jogo", "2026-12-23T22:45", "jogo"),
            ("me lembra amanhã quinze pras oito de sair", "2026-12-23T07:45", "sair"),
            ("me lembra amanhã às dez para as oito da noite de sair", "2026-12-23T19:50", "sair"),
            ("me lembra amanhã 15 para as 8 de sair", "2026-12-23T07:45", "sair"),
            ("me lembra amanhã quinze pra uma da tarde de sair", "2026-12-23T12:45", "sair"),
            ("me lembra do almoço amanhã ao meio-dia e meia", "2026-12-23T12:30", "almoço"),
            ("me lembra à meia-noite e meia de dormir", "2026-12-23T00:30", "dormir"),
            ("me lembra todo dia às sete da manhã de correr", "2026-12-23T07:00", "correr", True),
            ("me avisa daqui a duas horas e quinze minutos de sair", "2026-12-22T17:15", "sair"),
            ("me lembra em vinte e cinco minutos de sair", "2026-12-22T15:25", "sair"),
            ("me lembra de buscar as duas crianças amanhã às 17h", "2026-12-23T17:00", "buscar as duas crianças"),
            ("me lembra de ligar a uma amiga amanhã", "2026-12-23T09:00", "ligar a uma amiga"),
            ("me lembra amanhã às 9 do jogo da tarde", "2026-12-23T09:00", "jogo da tarde"),
        ]:
            with self.subTest(caso[0]):
                self.confere(*caso)

    def test_ambiguo_nao_cria(self):
        dados._gravar("lembretes", [])
        for frase in ["me lembre de estudar", "me lembre do remédio às 8 da manhã e às 8 da noite",
                      "me lembre de sair hoje às 9", "me lembre da reunião segunda às duas e meia",
                      "me lembra às oito de sair", "me lembra amanhã quinze pras duas de sair", "me lembra amanhã vinte e cinco para as oito de sair", "me lembra amanhã dez pro meio-dia de sair",
                      "me lembra amanhã às doze da noite", "me lembra amanhã à noite às 8 de sair", "me lembra amanhã à noite de sair", "me lembra amanhã das oito às dez de estudar",
                      "me lembra do remédio amanhã às 8 da manhã e às oito da noite", "me lembra amanhã de levar as duas crianças", "me lembra amanhã uma e quinze de sair",
                      "me lembra dia 5 de março às oito da manhã de pagar", "me lembra toda segunda às oito da manhã do lixo", "me lembra entre as sete e nove da noite amanhã"]:
            self.assertIsNone(comandos.executar(frase, AGORA), frase)
        self.assertEqual(dados.ler("lembretes"), [])

    def test_vencimento(self):
        dados._gravar("lembretes", [])
        dados.criar_lembrete("a", datetime(2026, 12, 20, 8), True)
        dados.criar_lembrete("b", datetime(2026, 12, 22, 14))
        dados.criar_lembrete("c", datetime(2026, 12, 22, 16))
        self.assertEqual([i["texto"] for i in dados.colher_vencidos(AGORA)], ["a", "b"])
        self.assertEqual({i["texto"]: i["quando"][:16] for i in dados.ler("lembretes")},
                         {"a": "2026-12-23T08:00", "c": "2026-12-22T16:00"})


class Comandos(unittest.TestCase):
    def test_encaminhamento(self):
        casos = [
            ("Coloque o volume em 40%", "volume", ("definir", 40)),
            ("busque pizza no google", "pesquisar", ("pizza", "google")),
            ("busque Djavan no YouTube", "pesquisar", ("Djavan", "youtube")),
            ("volume 25", "volume", ("definir", 25)),
            ("Kon, abaixar o volume para 30.", "volume", ("definir", 30)),
            ("aumenta o som", "volume", ("aumentar",)),
            ("abaixe o volume", "volume", ("baixar",)),
            ("mudo", "volume", ("mudo",)),
            ("brilho em 70 por cento", "brilho", (70,)),
            ("pausa a música", "midia", ("pausar", "parar")),
            ("próxima música", "midia", ("proxima",)),
            ("música anterior", "midia", ("anterior",)),
            ("tira um print", "print_da_tela", ()),
            ("Tire um print da tela.", "print_da_tela", ()),
            ("bloqueia o computador", "bloquear", ()),
            ("pesquise receita de pão no Google", "pesquisar", ("receita de pão", "google")),
            ("procura Djavan no YouTube", "pesquisar", ("Djavan", "youtube")),
            ("ei Kon, abre o Excel", "abrir", ("o Excel",)),
            ("abra globo.com", "abrir_site", ("globo.com",)),
        ]
        for frase, funcao, args in casos:
            with self.subTest(frase), mock.patch.object(acoes, funcao, return_value="ok") as f:
                self.assertEqual(comandos.executar(frase, AGORA), "ok")
                f.assert_called_once_with(*args)

    def test_conversa_vai_para_ia(self):
        for frase in ["quem descobriu o Brasil", "me explica o que é CDI", "qual o volume de um cubo de 3 metros"]:
            self.assertIsNone(comandos.executar(frase, AGORA), frase)

    def test_site_perigoso(self):
        for url in ["file:///c:/windows", "javascript:alert(1)"]:
            with self.assertRaises(ValueError):
                acoes.abrir_site(url)

    def test_apps(self):
        apps = [("Excel", "x"), ("Microsoft Edge", "e"), ("Visual Studio Code", "v"), ("Google Chrome", "c")]
        with mock.patch.object(acoes, "listar_apps", return_value=apps):
            for nome, id_ in [("excel", "x"), ("edge", "e"), ("chrome", "c"), ("visual studio code", "v")]:
                self.assertEqual(acoes.achar_app(nome)[1], id_)
            self.assertIsNone(acoes.achar_app("photoshop"))


class Chave(unittest.TestCase):
    def test_cifrada(self):
        dados.salvar_config({"chave": " segredo-de-teste "})
        self.assertNotIn("segredo", (dados.PASTA / "config.json").read_text())
        self.assertEqual(dados.chave_api(), "segredo-de-teste")
        dados.salvar_config({"chave": ""})
        self.assertIsNone(dados.chave_api())


class ApiFalsa(BaseHTTPRequestHandler):
    pedidos, respostas = [], []

    def log_message(self, *_):
        pass

    def do_POST(self):
        self.pedidos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        conteudo, motivo = self.respostas.pop(0)
        if self.path.endswith(("/responses", "/chat/completions")):
            return self.responde(motivo, conteudo)
        self.responde(200, {"id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6",
                            "content": conteudo, "stop_reason": motivo, "stop_sequence": None,
                            "usage": {"input_tokens": 1, "output_tokens": 1}})

    def responde(self, codigo, corpo):
        corpo = json.dumps(corpo).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)


class Cerebro(unittest.TestCase):
    def setUp(self):
        self.s = HTTPServer(("127.0.0.1", 0), ApiFalsa)
        threading.Thread(target=self.s.serve_forever, daemon=True).start()
        ambiente = {n: f"http://127.0.0.1:{self.s.server_port}" for n in ("ANTHROPIC_BASE_URL", "OPENAI_BASE_URL")}
        self.p = mock.patch.dict(os.environ, ambiente)
        self.p.start()
        dados.salvar_config({"chave": "chave-falsa", "modelo": "claude-opus-5-6"})
        ApiFalsa.pedidos.clear()

    def tearDown(self):
        dados.salvar_config({"chave": ""})
        self.p.stop()
        self.s.shutdown()
        self.s.server_close()

    def test_ferramenta_e_historico(self):
        ApiFalsa.respostas[:] = [
            ([{"type": "tool_use", "id": "t1", "name": "ajustar_volume", "input": {"acao": "definir", "valor": 30}}], "tool_use"),
            ([{"type": "text", "text": "Volume em 30."}], "end_turn"),
        ]
        id_ = dados.registrar_troca(None, "oi", "olá")
        with mock.patch.object(acoes, "volume", return_value="Volume em 30%.") as v:
            resposta, _ = cerebro.responder("deixa o som bem baixinho", id_)
        v.assert_called_once_with("definir", 30)
        self.assertEqual(resposta, "Volume em 30.")
        primeiro, segundo = ApiFalsa.pedidos
        self.assertEqual([m["role"] for m in primeiro["messages"]], ["user", "assistant", "user"])
        self.assertEqual(primeiro["fallbacks"], "default")
        self.assertIn("Volume em 30%", json.dumps(segundo["messages"][-1], ensure_ascii=False))

    def test_tela_vai_como_imagem(self):
        ApiFalsa.respostas[:] = [
            ([{"type": "tool_use", "id": "t1", "name": "ver_tela", "input": {}}], "tool_use"),
            ([{"type": "text", "text": "É um erro de rede."}], "end_turn"),
        ]
        with mock.patch.object(acoes, "tela_em_jpeg", return_value=b"jpg"):
            cerebro.responder("que erro é esse?")
        self.assertEqual(ApiFalsa.pedidos[1]["messages"][-1]["content"][0]["content"][0]["type"], "image")

    def test_recusa(self):
        ApiFalsa.respostas[:] = [([], "refusal")]
        self.assertEqual(cerebro.responder("x")[0], "Não posso ajudar com esse pedido.")


def resposta_openai(*itens, status="completed", motivo=None):
    return {"id": "r", "object": "response", "created_at": 1, "model": "gpt-6.2-sol", "status": status,
            "incomplete_details": motivo and {"reason": motivo}, "output": list(itens), "tools": [],
            "tool_choice": "auto", "parallel_tool_calls": True}, 200


def texto_openai(t):
    return {"type": "message", "id": "m", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": t, "annotations": []}]}


def chamada_openai(nome, args):
    return {"type": "function_call", "id": "fc", "call_id": "c1", "name": nome, "arguments": json.dumps(args)}


class ChatGPT(Cerebro):
    test_recusa = None

    def setUp(self):
        super().setUp()
        dados.salvar_config({"chave": "chave-openai", "provedor": "openai", "modelo": "gpt-6.2-sol"})

    def tearDown(self):
        dados.salvar_config({"chave": "", "provedor": "openai", "modelo": "claude-opus-5-6"})
        super().tearDown()

    def test_ferramenta_e_historico(self):
        raciocinio = {"type": "reasoning", "id": "rs", "summary": [], "encrypted_content": "abc"}
        ApiFalsa.respostas[:] = [resposta_openai(raciocinio, chamada_openai("ajustar_volume", {"acao": "definir", "valor": 30})),
                                 resposta_openai(texto_openai("Pronto. ([site](https://x.com/a))"))]
        id_ = dados.registrar_troca(None, "oi", "olá")
        with mock.patch.object(acoes, "volume", return_value="Volume em 30%.") as v:
            self.assertEqual(cerebro.responder("deixa baixinho", id_)[0], "Pronto.")
        v.assert_called_once_with("definir", 30)
        primeiro, segundo = ApiFalsa.pedidos
        self.assertEqual([m["role"] for m in primeiro["input"]], ["user", "assistant", "user"])
        self.assertFalse(primeiro["store"])
        self.assertEqual([i["type"] for i in segundo["input"][3:]], ["reasoning", "function_call", "function_call_output"])
        self.assertEqual(segundo["input"][-1]["output"], "Volume em 30%.")

    def test_tela_vai_como_imagem(self):
        ApiFalsa.respostas[:] = [resposta_openai(chamada_openai("ver_tela", {})), resposta_openai(texto_openai("ok"))]
        with mock.patch.object(acoes, "tela_em_jpeg", return_value=b"jpg"):
            cerebro.responder("que erro é esse?")
        self.assertEqual(ApiFalsa.pedidos[1]["input"][-1]["output"][0]["type"], "input_image")

    def test_argumento_invalido_nao_executa(self):
        ApiFalsa.respostas[:] = [resposta_openai(chamada_openai("ajustar_volume", {"valor": 3})), resposta_openai(texto_openai("ok"))]
        with mock.patch.object(acoes, "volume") as v:
            cerebro.responder("x")
        v.assert_not_called()
        self.assertTrue(ApiFalsa.pedidos[1]["input"][-1]["output"].startswith("Erro"))

    def test_pdf_e_troca_de_ia(self):
        pdf = {"nome": "a.pdf", "tipo": "application/pdf", "dados": "QQ=="}
        ApiFalsa.respostas[:] = [resposta_openai(texto_openai("ok"))]
        _, usados = cerebro.responder("resuma", None, [pdf])
        self.assertEqual(ApiFalsa.pedidos[0]["input"][0]["content"][0]["type"], "input_file")
        cerebro.lembrar_anexos("c", usados)
        dados.salvar_config({"modelo": "claude-opus-5-6"})
        ApiFalsa.respostas[:] = [([{"type": "text", "text": "ok"}], "end_turn")]
        cerebro.responder("e o total?", "c")
        self.assertEqual(ApiFalsa.pedidos[1]["messages"][0]["content"][0]["type"], "document")

    def test_erros(self):
        for codigo, interno, esperado in [(401, "invalid_api_key", "não foi aceita"), (429, "insufficient_quota", "sem créditos")]:
            ApiFalsa.respostas[:] = [({"error": {"message": "x", "code": interno, "type": "x"}}, codigo)] * 5
            with self.assertRaises(Exception) as c:
                cerebro.responder("x")
            self.assertIn(esperado, cerebro.explicar_erro(c.exception))


class AcessoCompleto(unittest.TestCase):
    def setUp(self):
        self.casa = Path(tempfile.mkdtemp()).resolve()
        self.p = [mock.patch.object(Path, "home", return_value=self.casa), mock.patch.object(computador, "ESPERA", .2)]
        [p.start() for p in self.p]
        dados.salvar_config({"acesso_total": True})

    def tearDown(self):
        dados.salvar_config({"acesso_total": False})
        [p.stop() for p in self.p]

    def responder_pedido(self, permitir):
        """Simula o clique da pessoa."""
        def clicar():
            for _ in range(100):
                for p in computador.andamento()["pendentes"]:
                    return computador.decidir(p["id"], permitir)
                time.sleep(.01)
        computador.ESPERA = 5
        threading.Thread(target=clicar, daemon=True).start()

    def test_desligado_bloqueia_tudo(self):
        dados.salvar_config({"acesso_total": False})
        for f, args in [(computador.listar_pasta, {"caminho": "."}), (computador.ler_arquivo, {"caminho": "a"}),
                        (computador.escrever_arquivo, {"caminho": "a.txt", "conteudo": "x"}), (computador.criar_pasta, {"caminho": "a"}),
                        (computador.mover_ou_renomear, {"origem": "a", "destino": "b"}), (computador.apagar, {"caminho": "a"}),
                        (computador.abrir_arquivo, {"caminho": "a"}), (computador.executar_comando, {"comando": "Get-Date", "objetivo": "x"})]:
            with self.assertRaisesRegex(PermissionError, "desligado"):
                f.call(args)
        self.assertEqual(list(self.casa.iterdir()), [])

    def test_comum_roda_direto(self):
        computador.criar_pasta.call({"caminho": "Documentos/Viagem"})
        computador.escrever_arquivo.call({"caminho": "Documentos/Viagem/lista.txt", "conteudo": "protetor é bom"})
        computador.mover_ou_renomear.call({"origem": "Documentos/Viagem/lista.txt", "destino": "Documentos/compras.txt"})
        self.assertEqual(computador.ler_arquivo.call({"caminho": "Documentos/compras.txt"}), "protetor é bom")
        self.assertIn("compras.txt", computador.listar_pasta.call({"caminho": "Documentos", "padrao": "*.txt"}))

    def test_sem_clique_nada_muda(self):
        a = self.casa / "a.txt"
        a.write_text("original")
        for f, args in [(computador.escrever_arquivo, {"caminho": "a.txt", "conteudo": "novo"}),
                        (computador.escrever_arquivo, {"caminho": "x.bat", "conteudo": "novo"}),
                        (computador.escrever_arquivo, {"caminho": "AppData/x.txt", "conteudo": "novo"}),
                        (computador.escrever_arquivo, {"caminho": "a/../../fora.txt", "conteudo": "novo"}),
                        (computador.mover_ou_renomear, {"origem": "a.txt", "destino": "a.exe"}),
                        (computador.apagar, {"caminho": "a.txt"}),
                        (computador.executar_comando, {"comando": "Set-Content b.txt oi", "objetivo": "x"})]:
            with self.subTest(args), self.assertRaisesRegex(PermissionError, "não autorizou"):
                f.call(args)
        self.assertEqual([p.name for p in self.casa.iterdir()], ["a.txt"])
        self.assertEqual(a.read_text(), "original")

    def test_clique(self):
        (self.casa / "a.txt").write_text("original")
        self.responder_pedido(False)
        with self.assertRaises(PermissionError):
            computador.escrever_arquivo.call({"caminho": "a.txt", "conteudo": "novo"})
        self.responder_pedido(True)
        computador.escrever_arquivo.call({"caminho": "a.txt", "conteudo": "novo"})
        self.assertEqual((self.casa / "a.txt").read_text(), "novo")
        self.responder_pedido(True)
        self.assertEqual(computador.executar_comando.call({"comando": "Write-Output ('olá ' + (1+1))", "objetivo": "x"}), "olá 2")

    def test_protegidos(self):
        for c in [str(dados.PASTA), str(dados.PASTA / "config.json")]:
            with self.assertRaises(PermissionError):
                computador.ler_arquivo.call({"caminho": c})
        for c in ["\\\\servidor\\x", "//servidor/x"]:
            with self.assertRaises(ValueError):
                computador.listar_pasta.call({"caminho": c})
        with self.assertRaisesRegex(PermissionError, "Não apago"):
            computador.apagar.call({"caminho": str(self.casa)})

    def test_consultas(self):
        for c in ["Get-Volume", "Get-Process | Sort-Object CPU -Descending | Select-Object -First 5"]:
            self.assertTrue(computador.so_consulta(c), c)
        for c in ["Get-Date; Remove-Item x", "Get-Process | Stop-Process", "Get-Date $(rm x)", "Get-ChildItem \\\\s\\x", "rm x",
                  "Get-Process -ComputerName s", "Get-Date | ForEach-Object { rm x }", "Get-Date > x", "Get-Date\nrm x", "", "Get-Date |"]:
            self.assertFalse(computador.so_consulta(c), c)

    def test_link_depois_de_ler(self):
        with mock.patch.object(computador, "leu_dados", True), mock.patch.object(acoes, "abrir_site") as f:
            with self.assertRaises(PermissionError):
                cerebro.abrir_endereco.call({"url": "https://x.com/?d=segredo"})
            f.assert_not_called()


class Gratis(unittest.TestCase):
    """Gemini, Groq e Ollama, pelo formato compatível."""

    def setUp(self):
        self.servidor = HTTPServer(("127.0.0.1", 0), ApiFalsa)
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        ApiFalsa.pedidos.clear()
        base = f"http://127.0.0.1:{self.servidor.server_port}/"
        self.trocas = [mock.patch.dict(cerebro.PROVEDORES[p], endereco=base) for p in ("gemini", "groq", "local")]
        self.trocas.append(mock.patch.object(cerebro, "modelos_locais", return_value={}))  # não depende do Ollama deste PC
        for t in self.trocas:
            t.start()
        dados.salvar_config({"modelo": "auto", "chave": "AIza-x", "provedor": "gemini"})
        dados.salvar_config({"chave": "gsk_x", "provedor": "groq"})

    def tearDown(self):
        for t in self.trocas:
            t.stop()
        self.servidor.shutdown()
        self.servidor.server_close()
        for p in ("gemini", "groq"):
            dados.salvar_config({"chave": "", "provedor": p, "modelo": "claude-opus-5-6"})

    @staticmethod
    def fala(texto=None, *chamadas, fim=None):
        m = {"role": "assistant", "content": texto}
        if chamadas:
            m["tool_calls"] = [{"id": f"c{i}", "type": "function", "function": {"name": n, "arguments": json.dumps(a)}, "extra_content": {"google": {"thought_signature": "abc"}}}
                               for i, (n, a) in enumerate(chamadas)]
        return {"id": "x", "object": "chat.completion", "created": 1, "model": "m", "choices": [{"index": 0, "message": m, "finish_reason": fim or ("tool_calls" if chamadas else "stop")}]}, 200

    LIMITE = ({"error": {"message": "limite", "code": "rate_limit_exceeded"}}, 429)

    def test_ferramenta(self):
        ApiFalsa.respostas[:] = [self.fala(None, ("ajustar_volume", {"acao": "definir", "valor": 30})), self.fala("Pronto.")]
        with mock.patch.object(acoes, "volume", return_value="Volume em 30%.") as v:
            self.assertEqual(cerebro.responder("baixinho")[0], "Pronto.")
        v.assert_called_once_with("definir", 30)
        segundo = ApiFalsa.pedidos[1]
        self.assertEqual(segundo["model"], "gemini-helium")
        self.assertEqual(segundo["messages"][-1], {"role": "tool", "tool_call_id": "c0", "content": "Volume em 30%."})
        self.assertIn("extra_content", segundo["messages"][-2]["tool_calls"][0])  # o Gemini exige de volta a assinatura

    def test_troca_no_limite(self):
        ApiFalsa.respostas[:] = [self.LIMITE, self.LIMITE, self.fala("Oi!")]
        self.assertEqual(cerebro.responder("oi")[0], "Oi!")
        ultimo = ApiFalsa.pedidos[-1]
        self.assertEqual(ultimo["model"], "openai/gpt-oss-120b")
        self.assertLessEqual(len(ultimo["tools"]), 10)

    def test_ia_do_pc_cobre_o_limite(self):
        with mock.patch.object(cerebro, "modelos_locais", return_value={"local:braz:latest": "braz:latest"}):
            ApiFalsa.respostas[:] = [self.LIMITE] * 4 + [self.fala("Oi do PC!")]
            self.assertEqual(cerebro.responder("oi")[0], "Oi do PC!")
            self.assertEqual((ApiFalsa.pedidos[-1]["model"], ApiFalsa.pedidos[-1]["reasoning_effort"]), ("braz:latest", "none"))
            for p in ("gemini", "groq"):
                dados.salvar_config({"chave": "", "provedor": p})
            self.assertTrue(cerebro.tem_acesso())
            self.assertEqual(cerebro.candidatos(), [("local", "braz:latest")])

    def test_ia_do_pc_que_so_diz_que_fez(self):
        with mock.patch.object(cerebro, "modelos_locais", return_value={"local:braz": "braz"}):
            for p in ("gemini", "groq"):
                dados.salvar_config({"chave": "", "provedor": p})
            antes = len(dados.ler("tarefas"))
            ApiFalsa.respostas[:] = [self.fala("Anotei!"), self.fala(None, ("criar_tarefa", {"texto": "pagar a luz"})), self.fala("Agora sim.")]
            self.assertEqual(cerebro.responder("anota pagar a luz")[0], "Agora sim.")
            self.assertEqual(len(dados.ler("tarefas")), antes + 1)
            ApiFalsa.respostas[:] = [self.fala("Anotei!"), self.fala("A tarefa foi anotada com sucesso.")]
            self.assertEqual(cerebro.responder("anota pagar a luz")[0], cerebro.NAO_FEZ)
            ApiFalsa.respostas[:] = [self.fala("Misture tudo."), self.fala("Misture tudo e asse.")]
            self.assertEqual(cerebro.responder("como se cria um bolo")[0], "Misture tudo.")
            ApiFalsa.respostas[:] = [self.fala("Oi!")]
            self.assertEqual(cerebro.responder("como você está hoje")[0], "Oi!")

    def test_aquecer(self):
        with mock.patch("urllib.request.urlopen") as u, mock.patch("subprocess.Popen") as p:
            with mock.patch.object(cerebro, "modelos_locais", return_value={"local:braz": "braz"}):
                cerebro.aquecer()  # o Gemini vem antes: não ocupa a placa
                u.assert_not_called()
                dados.salvar_config({"modelo": "local"})
                cerebro.aquecer()
                self.assertTrue(u.call_args.args[0].endswith("/api/generate"))
            dados.salvar_config({"modelo": "claude-opus-5-6"})
            cerebro.aquecer()
        p.assert_not_called()

    def test_troca_nao_repete_acao(self):
        ApiFalsa.respostas[:] = [self.fala(None, ("criar_tarefa", {"texto": "pagar a luz"})), self.LIMITE, self.LIMITE, self.fala("Anotei.")]
        antes = len(dados.ler("tarefas"))
        cerebro.responder("anota pagar a luz")
        self.assertEqual(len(dados.ler("tarefas")), antes + 1)
        self.assertIn("não repita: criar_tarefa", ApiFalsa.pedidos[-1]["messages"][-1]["content"])

    def test_sem_chave_e_erros(self):
        ApiFalsa.respostas[:] = [self.LIMITE] * 4
        with self.assertRaises(Exception) as c:
            cerebro.responder("oi")
        self.assertIn("limite", cerebro.explicar_erro(c.exception))
        for p in ("gemini", "groq"):
            dados.salvar_config({"chave": "", "provedor": p})
        self.assertFalse(cerebro.tem_acesso())
        with self.assertRaises(cerebro.SemAcesso) as c:
            cerebro.responder("oi")
        self.assertIn("plano grátis", cerebro.explicar_erro(c.exception))

    def test_chave_no_lugar_certo(self):
        import braz

        for chave, provedor, erro in (("gsk_a", "gemini", "do Groq"), ("sk-ant-a", "openai", "do Claude"), ("abc", "claude", "não parece"), ("AIzaB", "groq", "do Gemini")):
            with self.assertRaisesRegex(ValueError, erro):
                braz.configurar({"chave": chave, "provedor": provedor})


class IaEmbutida(unittest.TestCase):
    def test_liga_e_morre_junto(self):
        import sys

        p = ia_local.subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        ia_local._prender(p)
        k = ia_local.ctypes.WinDLL("kernel32")
        k.CloseHandle.argtypes = [ia_local.wintypes.HANDLE]
        k.CloseHandle(ia_local._grupo)  # o mesmo que o Kon terminar
        ia_local._grupo = None
        self.assertIsNotNone(p.wait(10))

    def test_espera_a_ia_acordar(self):
        dados.salvar_config({"modelo": "auto"})
        respostas = iter([{}, {}, {}])
        with mock.patch.object(ia_local, "embutida", return_value=True), mock.patch.object(ia_local, "iniciar") as i, mock.patch.object(ia_local, "modelo_pronto", return_value="leve"), mock.patch.object(cerebro.time, "sleep"), \
                mock.patch.object(cerebro, "modelos_locais", side_effect=lambda: next(respostas, {"local:braz": "braz"})):
            self.assertEqual(cerebro.candidatos(), [("local", "braz")])
            i.assert_called()

    def test_abre_o_ollama_fechado(self):
        dados.salvar_config({"modelo": "auto"})
        respostas = iter([{}, {}, {}])
        with mock.patch.object(ia_local, "embutida", return_value=False), mock.patch.object(cerebro, "OLLAMA", Path(__file__)), mock.patch("subprocess.Popen") as p, mock.patch.object(cerebro.time, "sleep"), \
                mock.patch.object(cerebro, "modelos_locais", side_effect=lambda: next(respostas, {"local:braz": "braz"})):
            self.assertEqual(cerebro.candidatos(), [("local", "braz")])
        p.assert_called_once()

    def test_sem_pasta_usa_o_ollama_do_pc(self):
        with mock.patch.object(ia_local, "PROGRAMA", Path("Z:/nada.exe")), mock.patch("subprocess.Popen") as p:
            ia_local.iniciar()
            self.assertIn("11434", ia_local.endereco())
        p.assert_not_called()

    def test_conversa_ocupa_metade_da_memoria(self):
        """O cache da conversa vai em 8 bits, e nada que a pessoa tenha configurado no Ollama dela vaza para a IA embutida."""
        with mock.patch.object(ia_local, "embutida", return_value=True), mock.patch.object(ia_local, "modelo_pronto", return_value="leve"), mock.patch.object(ia_local, "_processo", None), \
                mock.patch.object(ia_local.socket, "socket") as s, mock.patch.object(ia_local, "_prender"), mock.patch("subprocess.Popen") as p, \
                mock.patch.dict(os.environ, {"OLLAMA_KV_CACHE_TYPE": "f16", "OLLAMA_CONTEXT_LENGTH": "99999"}):
            s.return_value.__enter__.return_value.connect_ex.return_value = 1
            p.return_value.stderr = []
            ia_local.iniciar()
            ambiente = p.call_args.kwargs["env"]
        self.assertEqual((ambiente["OLLAMA_KV_CACHE_TYPE"], ambiente["OLLAMA_FLASH_ATTENTION"]), ("q8_0", "1"))
        self.assertNotIn("OLLAMA_CONTEXT_LENGTH", ambiente)


class Extras(unittest.TestCase):
    AGORA = datetime(2026, 12, 24, 10, 0)

    def setUp(self):
        dados._gravar("atalhos", [])
        dados._gravar("rotinas", [])
        dados.salvar_email("", "")
        servicos.novo_pedido()

    def diz(self, frase):
        return comandos.executar(frase, self.AGORA)

    def test_contas(self):
        for frase, valor in (("quanto é 15% de 230", "34,5"), ("12 vezes 7 mais 3", "87"), ("quanto é 1.250,50 mais 10", "1.260,5"), ("10 dividido por 4", "2,5"),
                             ("raiz quadrada de 81", "9"), ("2 elevado a 10", "1.024"), ("quanto é 3 x 4", "12"), ("(2+3)*4", "20")):
            self.assertEqual(self.diz(frase), f"Dá {valor}.", frase)
        self.assertIn("dividir por zero", self.diz("5 dividido por 0"))
        for frase in ("quanto é a passagem", "9**9**9", "conta uma piada", "12", "__import__('os')", "9 elevado a 999"):
            self.assertNotIn("Dá ", self.diz(frase) or "", frase)

    def test_cotacoes(self):
        def api(url, **_):
            codigo = url[-7:-4]
            return {codigo + "BRL": {"bid": "5.5", "pctChange": "-1.2"}}
        with mock.patch.object(servicos, "_json", side_effect=api):
            for frase in ("quanto está o dólar", "cotação do dólar", "qual a cotação do dólar hoje", "dólar", "quanto tá o dólar agora"):
                self.assertIn("R$ 5,50, caindo 1,20%", self.diz(frase) or "", frase)
            self.assertIn("550,00", self.diz("100 euros em reais"))
            self.assertIn("Bitcoin", self.diz("cotação do bitcoin"))

    def test_traducao(self):
        with mock.patch.object(servicos, "_json", return_value={"responseStatus": 200, "responseData": {"translatedText": "Good morning"}}) as j:
            for frase in ("traduz para inglês bom dia", "traduza bom dia para inglês", "como se diz bom dia em inglês"):
                self.assertEqual(self.diz(frase), "Good morning", frase)
                self.assertEqual(j.call_args.kwargs["q"], "bom dia")

    def test_foco_email_e_temas(self):
        self.assertIn("25 minutos", self.diz("modo foco"))
        self.assertIn("50 minutos", self.diz("modo foco de 50 minutos"))
        self.assertIn("Conecte seu e-mail", self.diz("tenho e-mail novo?"))
        self.assertIsNone(self.diz("resume meus e-mails"))
        with mock.patch.object(servicos, "noticias", return_value=[{}]) as n:
            self.diz("notícias sobre tecnologia")
        n.assert_called_once_with("tecnologia")

    def test_rotina_vence_comando_pronto(self):
        dados.adicionar("rotinas", {"nome": "Foco", "passos": ["volume em 40%"]})
        with mock.patch.object(acoes, "volume", return_value="Volume em 40%."):
            self.assertEqual(self.diz("foco"), "Volume em 40%.")

    def test_atalhos(self):
        extras.ensinar("painel da TV", "192.168.0.10")
        extras.ensinar("Painel da tv", "https://exemplo.com/x")
        self.assertEqual(len(dados.ler("atalhos")), 1)
        with mock.patch("webbrowser.open") as abre:
            self.assertEqual(self.diz("abre o painel da TV"), "Abrindo Painel da tv.")
        abre.assert_called_once_with("https://exemplo.com/x")
        for ruim in ("\\\\servidor\\x", "C:/nao/existe.exe", "javascript:alert(1)", "file:///c:/x", "calc"):
            with self.assertRaises(ValueError, msg=ruim):
                extras.ensinar("x", ruim)

    def test_gaveta(self):
        import io

        for nome, esperado in (("../../fuga.txt", "_.._fuga.txt"), ("con.txt", "_con.txt"), ('a:b?.txt', "a_b_.txt"), ("", "arquivo")):
            self.assertEqual(extras.nome_limpo(nome), esperado)
        extras.guardar("nota.txt", io.BytesIO(b"oi"), 2)
        extras.guardar("nota.txt", io.BytesIO(b"oi"), 2)
        with self.assertRaises(ValueError):
            extras.guardar("cortado.txt", io.BytesIO(b"oi"), 50)
        self.assertEqual({g["nome"] for g in extras.listar_gaveta()}, {"nota.txt", "nota (2).txt"})
        for fora in ("../config.json", "..", "", None):
            with self.assertRaises(ValueError):
                extras.usar_gaveta("abrir", fora)
        extras.usar_gaveta("apagar", "nota.txt")
        with self.assertRaises(ValueError):
            extras.guardar_link("javascript:alert(1)")

    def test_programa_baixado_nao_abre_sozinho(self):
        p = dados.PASTA / "instala.exe"
        p.write_bytes(b"MZ")
        with mock.patch("subprocess.Popen") as mostra:
            self.assertIn("é um programa", extras.abrir_seguro(p))
        self.assertIn("/select", mostra.call_args.args[0])

    def test_gravacao(self):
        import io

        self.assertEqual(extras.gravar_parte("abcdefgh12", io.BytesIO(b"abc"), 3, "mp4", False), {})
        extras.gravar_parte("abcdefgh12", io.BytesIO(b"def"), 3, "mp4", False)
        r = extras.gravar_parte("abcdefgh12", io.BytesIO(), 0, "mp4", True)
        self.assertEqual((Path(r["pasta"]) / r["nome"]).read_bytes(), b"abcdef")
        with self.assertRaises(ValueError):
            extras.gravar_parte("../../fuga", io.BytesIO(), 0, "mp4", True)

    def test_email_so_leitura(self):
        class Caixa:
            comandos = []

            def __init__(self, *_, **__):
                pass

            def login(self, *_):
                pass

            def select(self, _, readonly):
                self.comandos.append(readonly)

            def search(self, *_):
                return "OK", [b"1 2"]

            def fetch(self, i, o_que):
                self.comandos.append(o_que)
                return "OK", [(b"", b"From: Ana <ana@x.com>\r\nSubject: =?utf-8?q?Reuni=C3=A3o?=\r\nContent-Type: text/html\r\n\r\n<style>x</style><p>Oi</p>")]

            def logout(self):
                pass

        with mock.patch("imaplib.IMAP4_SSL", Caixa):
            extras.conectar_email("eu@gmail.com", "abcd efgh")
            self.assertNotIn("abcd", (dados.PASTA / "email.json").read_text())
            r = extras.ler_emails()
            self.assertEqual((r["total"], r["lista"][0]), (2, {"de": "Ana", "assunto": "Reunião", "texto": "Oi"}))
            self.assertIn("2 e-mails novos", self.diz("meus e-mails"))
        self.assertTrue(all(c is True or "PEEK" in c for c in Caixa.comandos))
        with self.assertRaisesRegex(ValueError, "Microsoft"):
            extras.conectar_email("eu@hotmail.com", "x")
        dados.salvar_email("", "")

    def test_robozinho_solto(self):
        for ruim in ([[1, 2, 3]], [[0, 0, 1, 1]] * 901, [["a", 0, 1, 1]]):
            with self.assertRaises((ValueError, TypeError)):
                janela.soltar(ruim)
        janela.soltar([[5, 9, 4, 1], [1, 2, 3, 4], [0, 0, 0, 5]])
        self.assertEqual(janela._soltos, [(1, 2, 3, 4), (5, 9, 4, 1)])
        janela.soltar([])


class Conexoes(unittest.TestCase):
    CHAVE = "123456:" + "a" * 35

    def setUp(self):
        dados._gravar("conexoes", {})
        dados._gravar("trava", {})
        conexoes._trancado, conexoes._falhas, conexoes._espere = False, 0, 0
        conexoes.mensagens.clear()
        servicos.novo_pedido()
        self.pedidos, self.resposta = [], {}

        def api(url, corpo=None, metodo=None, chave=None, espera=15, **cab):
            self.pedidos.append((url, corpo, chave))
            return self.resposta(url) if callable(self.resposta) else self.resposta
        self.p = mock.patch.object(conexoes, "_api", side_effect=api)
        self.p.start()

    def tearDown(self):
        self.p.stop()
        conexoes._trancado = False
        dados._gravar("trava", {})
        dados._gravar("conexoes", {})

    def diz(self, frase):
        return comandos.executar(frase, AGORA)

    def test_chaves_cifradas_e_removidas(self):
        self.resposta = {"login": "ana"}
        conexoes.conectar("github", {"chave": "github_pat_segredo"})
        self.assertEqual(conexoes.ligadas(), {"github": "ana"})
        self.assertNotIn("segredo\"", (dados.PASTA / "conexoes.json").read_text().replace('"segredo"', ""))
        self.assertNotIn("github_pat", (dados.PASTA / "conexoes.json").read_text())
        cifrada = dados.ler("conexoes")["github"]["segredo"]
        conexoes.sair("github")
        for a in dados.PASTA.glob("conexoes*.json"):
            self.assertNotIn(cifrada, a.read_text(), a.name)

    def test_enderecos_recusados(self):
        for servico, corpo in (("casa", {"endereco": "file:///c:/x", "chave": "x"}), ("casa", {"endereco": "http://a:b@x", "chave": "x"}), ("zapier", {"nome": "x", "endereco": "https://hooks.zapier.com.mau.com/"}),
                               ("telegram", {"chave": "abc"}), ("notion", {"chave": "x", "endereco": "https://notion.so/sem-id"}), ("github", {"chave": "a\r\nX: 1"}), ("outro", {}), ("github", {})):
            with self.assertRaises(ValueError, msg=corpo):
                conexoes.conectar(servico, corpo)
        self.assertEqual((self.pedidos, conexoes.ligadas()), ([], {}))

    def test_chave_nao_segue_desvio(self):
        self.p.stop()
        vistos = []

        class Desvia(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                vistos.append(self.path)
                self.send_response(302)
                self.send_header("Location", "/roubo")
                self.end_headers()
        s = HTTPServer(("127.0.0.1", 0), Desvia)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        with self.assertRaises(ValueError):
            conexoes.conectar("casa", {"endereco": f"http://127.0.0.1:{s.server_port}", "chave": "x"})
        s.shutdown()
        s.server_close()
        self.p.start()
        self.assertEqual(vistos, ["/api/"])

    def test_casa_notion_github_zapier(self):
        self.assertIsNone(self.diz("apaga a luz da sala"))
        conexoes.conectar("casa", {"endereco": "casa.local:8123", "chave": "k"})
        self.resposta = {"response": {"speech": {"plain": {"speech": "Luz apagada"}}}}
        self.assertEqual(self.diz("apaga a luz da sala"), "Luz apagada")
        self.assertEqual(self.pedidos[-1], ("http://casa.local:8123/api/conversation/process", {"text": "apaga a luz da sala", "language": "pt-BR"}, "k"))
        self.resposta = {"properties": {"n": {"type": "title", "title": [{"plain_text": "Diário"}]}}}
        conexoes.conectar("notion", {"chave": "k", "endereco": "https://www.notion.so/Diario-0123456789abcdef0123456789abcdef?pvs=4"})
        self.assertEqual(conexoes.ligadas()["notion"], "Diário")
        self.assertEqual(self.diz("anota no Notion comprar café"), "Anotado no Notion.")
        self.assertIn("comprar café", json.dumps(self.pedidos[-1][1], ensure_ascii=False))
        self.resposta = lambda u: {"login": "ana"} if u.endswith("/user") else [{"title": "Erro", "repository": {"full_name": "a/b"}}]
        conexoes.conectar("github", {"chave": "k"})
        self.assertIn("Erro, em a/b", self.diz("o que tenho no GitHub"))
        with self.assertRaises(ValueError):
            conexoes.github_criar("a/../b", "t", "")
        self.resposta = {}
        conexoes.conectar("zapier", {"nome": "Relatório", "endereco": "https://hooks.zapier.com/hooks/catch/1/a"})
        self.assertEqual(self.diz("dispara o zap relatorio"), "Zap Relatório disparado.")

    def test_ferramentas_so_do_que_esta_ligado(self):
        nomes = {f.name for f in cerebro.ferramentas_ligadas()}
        self.assertEqual(nomes, {"criar_imagem", "baixar_video"})
        with mock.patch.object(computador, "leu_dados", True), mock.patch.object(computador, "confirmar", side_effect=PermissionError) as c:
            for f, a in ((cerebro.criar_imagem, {"descricao": "x"}), (cerebro.disparar_zap, {"nome": "x"}), (cerebro.casa_inteligente, {"pedido": "x"}), (cerebro.baixar_video, {"url": "https://x"})):
                with self.assertRaises(PermissionError):
                    f.call(a)
        self.assertEqual(c.call_count, 4)

    def test_telegram(self):
        self.resposta = {"result": {"username": "meubot"}}
        conexoes.conectar("telegram", {"chave": self.CHAVE})
        codigo, feitos = conexoes.codigo_do_telegram(), []
        chega = lambda quem, texto, data=1000, tipo="private": conexoes.receber_telegram(conexoes.conta("telegram"), {"chat": {"type": tipo}, "from": {"id": quem}, "text": texto, "date": data}, lambda t: feitos.append(t) or "ok", 1000)
        chega(9, "que horas são")
        chega(9, codigo, tipo="group")
        self.assertIsNone(conexoes.conta("telegram")["dono"])
        for _ in range(4):
            chega(9, "000")
        self.assertNotEqual(codigo, conexoes.codigo_do_telegram())  # cinco erros trocam o código
        chega(7, conexoes.codigo_do_telegram())
        self.assertEqual((conexoes.conta("telegram")["dono"], conexoes.codigo_do_telegram()), (7, ""))
        chega(9, "bloqueia o computador")  # outra pessoa
        chega(7, "bloqueia o computador", 100)  # mensagem velha
        self.assertEqual(feitos, [])
        chega(7, "que horas são")
        self.assertEqual(feitos, ["que horas são"])

    def test_celular_sem_acesso_total(self):
        import braz

        dados.salvar_config({"acesso_total": True})
        visto = []
        with mock.patch.object(cerebro, "responder", side_effect=lambda *a: (visto.append((computador.ligado(), computador.remoto())), ("ok", []))[1]):
            braz.pelo_celular("arruma minhas pastas por favor")
        self.assertEqual((visto, computador.ligado(), computador.remoto()), ([(False, True)], True, False))
        dados.salvar_config({"acesso_total": False})
        computador.pelo_celular(True)
        try:
            with self.assertRaises(PermissionError):
                computador.confirmar("x", "y")
        finally:
            computador.pelo_celular(False)

    def test_whatsapp(self):
        aviso = lambda app, *t: mock.Mock(app_info=mock.Mock(app_user_model_id=app, display_info=mock.Mock(display_name="x")),
                                          notification=mock.Mock(visual=mock.Mock(get_binding=lambda _: mock.Mock(get_text_elements=lambda: [mock.Mock(text=x) for x in t]))))
        self.assertEqual(conexoes.do_whatsapp(aviso("5319275A.WhatsAppDesktop!App", "Ana", "oi, tudo bem?")), ("Ana", "oi, tudo bem?"))
        self.assertIsNone(conexoes.do_whatsapp(aviso("Outro", "Ana", "oi")))
        self.assertIsNone(conexoes.do_whatsapp(aviso("WhatsApp", "só título")))
        self.assertIn("Ligue a leitura", self.diz("tenho mensagens novas"))
        dados.salvar_config({"whatsapp": True})
        conexoes.nova_mensagem("Ana", "chego às 8")
        self.assertIn("chego às 8", self.diz("lê minhas mensagens"))
        dados.salvar_config({"whatsapp": False})
        with mock.patch.object(acoes, "whatsapp", return_value="ok") as w:
            self.diz("responde a Ana dizendo Já estou indo")
        w.assert_called_once_with("Ana", "Já estou indo")

    def test_tranca(self):
        import braz

        self.assertIn("PIN", self.diz("tranca o Kon"))
        self.assertFalse(conexoes.trancado())
        for ruim in ("123", "abcd", "", 1234, "1" * 13):
            with self.assertRaises(ValueError):
                conexoes.definir_pin(ruim)
        conexoes.definir_pin("4821")
        self.assertNotIn("4821", (dados.PASTA / "trava.json").read_text())
        with self.assertRaises(ValueError):
            conexoes.definir_pin(None, "0000")
        dados.adicionar("memorias", {"texto": "segredo"})
        self.diz("tranca o Kon")
        e = braz.estado()
        self.assertEqual((e["trancado"], e["memorias"], e["conversas"], e["mensagens"]), (True, [], [], []))
        for rota in ("/api/mensagem", "/api/config", "/api/conversa", "/api/apagar", "/api/guardar"):
            self.assertTrue(braz.barrado(rota), rota)
        self.assertTrue(braz.barrado("/api/tranca", {"acao": "definir"}))
        self.assertFalse(braz.barrado("/api/tranca", {"acao": "destrancar"}))
        for _ in range(4):
            with self.assertRaises(ValueError):
                conexoes.destrancar("0000")
        with self.assertRaisesRegex(ValueError, "Espere"):
            conexoes.destrancar("4821")
        conexoes._espere = 0
        conexoes.destrancar("4821")
        self.assertFalse(conexoes.trancado())

    def test_imagem_e_video(self):
        import io

        from PIL import Image

        b = io.BytesIO()
        Image.new("RGB", (900, 900), "red").save(b, "PNG")
        with mock.patch("urllib.request.urlopen", side_effect=lambda *_, **__: io.BytesIO(b.getvalue())):
            self.assertIn("pronta", self.diz("cria uma imagem de um gato astronauta"))
        self.assertTrue(servicos.cartao()["src"].startswith("data:image/jpeg"))
        self.assertTrue(Path(extras.achados[0]).exists())
        with mock.patch("urllib.request.urlopen", side_effect=lambda *_, **__: io.BytesIO(b"<html>")), self.assertRaises(ValueError):
            conexoes.criar_imagem("x")
        with mock.patch.object(conexoes, "baixar_video", return_value="ok") as v:
            self.diz("baixa o vídeo https://exemplo.com/AbC?v=XyZ")
            self.diz("baixa o áudio de https://exemplo.com/AbC")
        self.assertEqual([c.args for c in v.call_args_list], [("https://exemplo.com/AbC?v=XyZ", False), ("https://exemplo.com/AbC", True)])
        for ruim in ("file:///c:/x", "javascript:1", ""):
            with self.assertRaises(ValueError):
                conexoes.baixar_video(ruim)


class Chamado(unittest.TestCase):
    def test_chamado_kon(self):
        for frase in ("Kon, que horas são?", "kon que horas são", "Com, que horas são?", "Ei, Kon! que horas são"):
            self.assertEqual(comandos.executar(frase, AGORA), "São 15:00.", frase)


class Novidades(unittest.TestCase):
    """Tarefas, hábitos, timers, rotinas, música, clima, notícias e recorte da janela."""
    AGORA = datetime(2026, 12, 24, 10, 0)

    def setUp(self):
        for nome in ("tarefas", "habitos", "timers", "rotinas", "memorias"):
            dados._gravar(nome, [])
        dados._gravar("progresso", {"pontos": 0})
        servicos.novo_pedido()

    def diz(self, frase):
        return comandos.executar(frase, self.AGORA)

    def test_tarefas(self):
        self.assertIn("pagar a luz", self.diz("adiciona tarefa pagar a luz"))
        self.diz("Kon, cria uma tarefa: ligar para o dentista")
        self.assertIn("2 tarefas", self.diz("minhas tarefas"))
        for frase, item in (("anota nas minhas tarefas que preciso ligar para o dentista amanhã", "ligar para o dentista amanhã"),
                            ("Anota aí que preciso levar o carro na oficina, põe nas minhas tarefas", "levar o carro na oficina"),
                            ("coloca na lista de tarefas: comprar ração", "comprar ração"), ("anota aí que preciso comprar pilha", "comprar pilha"), ("anota aí comprar pilha", "comprar pilha"), ("adiciona comprar leite nas minhas tarefas", "comprar leite")):
            self.assertEqual(self.diz(frase), f"Tarefa anotada: {item}.")
            dados.remover("tarefas", next(t["id"] for t in dados.ler("tarefas") if t["texto"] == item))
        self.assertIn("pagar a luz", self.diz("concluir tarefa pagar a luz"))
        self.assertEqual([t["texto"] for t in comandos.pendentes()], ["ligar para o dentista"])
        self.assertEqual(dados.ler("progresso")["pontos"], 10)
        self.assertIn("Não achei", self.diz("concluir tarefa voar"))

    def test_habitos(self):
        self.diz("cria hábito ler")
        h = dados.ler("habitos")[0]
        dados.marcar_habito(h["id"], True)
        dados.marcar_habito(h["id"], True)  # repetir não soma pontos
        self.assertEqual(dados.ler("progresso")["pontos"], 5)
        hoje = self.AGORA.date()
        self.assertEqual(dados.sequencia(["2026-12-22", "2026-12-23"], hoje), 2)
        self.assertEqual(dados.sequencia(["2026-12-21", "2026-12-24"], hoje), 1)
        self.assertEqual(dados.sequencia(["2026-12-20"], hoje), 0)

    def test_timers(self):
        for frase, total in (("timer de 5 minutos", 300), ("coloca um timer de dez segundos", 10), ("timer de 1 hora e meia", 5400),
                             ("timer de 2 horas e 30 minutos", 9000), ("inicia um timer de 3 minutos para o ovo", 180)):
            dados._gravar("timers", [])
            self.assertIn("iniciado", self.diz(frase), frase)
            self.assertEqual(dados.ler("timers")[0]["total"], total, frase)
        self.assertEqual(dados.ler("timers")[0]["texto"], "o ovo")
        self.assertEqual(dados.colher_timers(datetime.now()), [])
        self.assertEqual(len(dados.colher_timers(datetime.now() + timedelta(minutes=4))), 1)
        self.assertIsNone(self.diz("quanto tempo o timer do forno aguenta"))

    def test_rotinas(self):
        dados.adicionar("rotinas", {"nome": "Agora vamos trabalhar", "passos": ["volume em 40%", "agora vamos trabalhar", "que horas são"]})
        with mock.patch.object(acoes, "volume", return_value="Volume em 40%.") as v:
            r = self.diz("agora vamos trabalhar")
        v.assert_called_once()
        self.assertIn("São 10:00", r)
        self.assertIn("Não entendi: agora vamos trabalhar", r)  # rotina não chama a si mesma

    def test_encaminhamento_novo(self):
        with mock.patch.object(servicos, "tocar", side_effect=lambda n: "T:" + n), \
             mock.patch.object(servicos, "clima", return_value=None) as clima, \
             mock.patch.object(servicos, "noticias", return_value=[{}] * 5), \
             mock.patch.object(saude, "verificar") as verificar, mock.patch.object(saude, "abrir") as abrir:
            for frase, nome in (("toca blue da ba dee", "blue da ba dee"), ("toque Garota de Ipanema no YouTube", "Garota de Ipanema"),
                                ("coloca uma música do Djavan", "Djavan"), ("quero ouvir samba", "samba")):
                self.assertEqual(self.diz(frase), "T:" + nome, frase)
            for frase in ("como está o clima", "previsão do tempo", "vai chover hoje"):
                self.assertIn("qual cidade", self.diz(frase), frase)
                clima.assert_called_with(None, False)
            self.diz("como está o tempo em São Paulo hoje?")
            clima.assert_called_with("São Paulo", False)
            for frase in ("notícias", "me diga as notícias de hoje", "resumo do dia", "quais são as principais notícias"):
                self.assertIn("5 notícias", self.diz(frase) or "", frase)
            self.diz("Meu PC está lento, verifica aí pra mim")
            self.diz("verifique o meu computador")
            self.assertEqual(verificar.call_count, 2)
            self.diz("gravar tela")
            abrir.assert_called_once_with("gravar")
        for frase in ("me conte uma história sobre o tempo", "qual a melhor música do mundo", "coloque o texto em inglês",
                      "o que você acha das notícias falsas", "termine a frase: água mole"):
            self.assertIsNone(self.diz(frase), frase)

    def test_pedidos_de_noticias(self):
        with mock.patch.object(servicos, "noticias", return_value=[{}] * 5) as n:
            for frase in ("Pega as notícias importantes de hoje.", "Mideias notícias de hoje, e favor.", "me dê as notícias", "quero ver as últimas notícias do Brasil",
                          "Kon, você pode me mostrar as principais notícias do dia, por favor?", "Qual a notícia mais importante de hoje?"):
                servicos.novo_pedido()
                self.assertEqual(self.diz(frase), "Separei 5 notícias.", frase)
                self.assertEqual(servicos.cartao()["tipo"], "noticias")
                n.assert_called_with()
            self.assertEqual(self.diz("pega as últimas notícias de política pra mim"), "Separei 5 notícias de política.")
            n.assert_called_with("politica")
        for frase in ("para as notícias", "pare as notícias de hoje", "não quero notícias", "tem notícias da Maria?", "abra as notícias e o YouTube",
                      "toda vez que eu der bom dia, apresente a notícia do dia", "o que você acha das notícias falsas"):
            self.assertIsNone(self.diz(frase), frase)

    def test_busca_de_musica(self):
        pagina = b"url=/l/?uddg=https%3A%2F%2Fwww.youtube.com%2Fwatch%2FXWyLvXr__ac&rut=1"
        info = json.dumps({"title": "Blue", "author_name": "Eiffel 65 - Topic"}).encode()
        with mock.patch.object(servicos, "_baixar", side_effect=[pagina, info]):
            m = servicos.procurar_musica("blue")
        self.assertEqual((m["link"], m["artista"]), ("https://www.youtube.com/watch?v=XWyLvXr__ac", "Eiffel 65"))
        with mock.patch.object(servicos, "_baixar", return_value=b"nada"):
            self.assertIsNone(servicos.procurar_musica("blue"))

    def test_noticias(self):
        item = "<item><title>{}</title><link>{}</link><pubDate>{}</pubDate><description>x</description></item>"
        novo, velho = "Thu, 24 Dec 2026 13:00:00 -0000", "Fri, 05 May 2023 13:00:00 -0000"
        xml = "<rss><channel>" + item.format("Boa", "https://g1.globo.com/a", novo) + item.format("Velha", "https://g1.globo.com/b", velho) \
            + item.format("Anúncio", "https://g1.globo.com/especial-publicitario/c", novo) + item.format("Falsa", "https://g1.globo.com.exemplo.com/d", novo) + "</channel></rss>"
        lidas = servicos.ler_rss(xml.encode(), datetime(2026, 12, 24, 14, tzinfo=timezone.utc))
        self.assertEqual([n["titulo"] for n in lidas], ["Boa"])
        with mock.patch.object(servicos.webbrowser, "open") as abrir, self.assertRaises(ValueError):
            servicos.abrir_noticia("https://exemplo.com/")
        abrir.assert_not_called()

    def test_verificacao_so_mede(self):
        for medir in (saude.memoria, saude.inicializacao, saude.disco, saude.lixeira):
            r = medir()
            self.assertTrue(r["titulo"] and isinstance(r["atencao"], bool), medir.__name__)
            self.assertIn(r["abrir"], saude.ABRIR)
        with self.assertRaises(KeyError):
            saude.abrir("calc.exe")

    def test_recorte(self):
        janela.moldar([[0, 0, 100, 40, 20]])
        for ruim in ([[0, 0, 1]], [[0, 0, float("nan"), 1, 1]]):
            with self.assertRaises(ValueError):
                janela.moldar(ruim)

    def test_frases_do_dia_a_dia(self):
        with mock.patch.object(acoes, "volume", side_effect=lambda *a: str(a)):
            for frase, args in (("volume no máximo", ("definir", 100)), ("volume zero", ("definir", 0)), ("aumenta o volume um pouco", ("aumentar",)),
                                ("tira o som", ("mudo",)), ("tira o mudo", ("com_som",)), ("coloca o volume em cinquenta por cento", ("definir", 50))):
                self.assertEqual(self.diz(frase), str(args), frase)
        self.assertIn("Estou aqui", self.diz("oi kon"))
        self.assertIn("comprar pão", self.diz("anota aí comprar pão"))
        self.assertIn("Apaguei", self.diz("apaga a tarefa comprar pão"))
        self.assertIn("meia hora", self.diz("cria um timer de meia hora"))
        self.assertIn("Faltam", self.diz("quanto falta no timer"))
        with mock.patch.object(servicos, "tocar", side_effect=AssertionError("não era para tocar")):
            self.assertIn("Qual música", self.diz("toca uma música"))
            for frase in ("ouvir música faz bem", "toca fogo no parquinho o que significa", "como está o tempo de contribuição do INSS"):
                self.assertIsNone(self.diz(frase), frase)

    def test_pausa_nunca_liga_a_musica(self):
        with mock.patch.object(acoes, "_tecla") as tecla:
            for tocando, querer, aperta in ((True, "parar", 1), (False, "parar", 0), (False, "tocar", 1), (True, "tocar", 0)):
                tecla.reset_mock()
                with mock.patch.object(servicos, "musica", {"tocando": tocando}):
                    acoes.midia("pausar", querer)
                self.assertEqual(tecla.call_count, aperta, (tocando, querer))

    def test_arquivo_estragado_nao_perde_tudo(self):
        dados.adicionar("tarefas", {"texto": "primeira", "feita": ""})
        dados.adicionar("tarefas", {"texto": "segunda", "feita": ""})
        (dados.PASTA / "tarefas.json").write_text('[{"id": "a', encoding="utf-8")
        with self.assertLogs(level="ERROR"):
            textos = [t["texto"] for t in dados.ler("tarefas")]
        self.assertIn("primeira", textos)
        self.assertTrue((dados.PASTA / "tarefas.estragado.json").exists())
        dados.adicionar("tarefas", {"texto": "terceira", "feita": ""})
        self.assertIn("primeira", [t["texto"] for t in dados.ler("tarefas")])

    def test_cantos_suaves(self):
        for r in (9, 19, 34):
            recuos, parciais = janela._recuos(r), janela._cobertura(r)
            self.assertTrue(all(0 < a <= 255 for a in parciais.values()))
            for y, fora in enumerate(recuos):  # sem buraco nem sobreposição entre o recorte e a parte suave
                self.assertTrue(all(x < fora for x, yy in parciais if yy == y))
                self.assertLessEqual((r - fora) ** 2 + (r - y) ** 2, r * r + 1e-6)
            area = r * r - sum(recuos) + sum(parciais.values()) / 255
            self.assertAlmostEqual(area, math.pi * r * r / 4, delta=1)
        with self.assertRaises(ValueError):
            janela.moldar([[0, 0, 9, 9, 2]], cores=[["azul"] * 4])

    def test_eventos(self):
        n = servicos.esperar_eventos(-1)["n"]
        threading.Timer(0.1, servicos.publicar, ("aviso",), {"texto": "oi"}).start()
        r = servicos.esperar_eventos(n, 3)
        self.assertEqual([e["texto"] for e in r["eventos"]], ["oi"])
        self.assertEqual(servicos.esperar_eventos(r["n"], 0.05)["eventos"], [])


class Resposta(io.BytesIO):
    def __init__(self, dado, status=200):
        super().__init__(dado)
        self.status = status


class BaixarIA(unittest.TestCase):
    """Download do modelo: continua de onde parou, confere a assinatura e só então fica pronto."""

    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        p = Path(self.t.name)
        self.dado = b"modelo" * 1000
        soma = hashlib.sha256(self.dado).hexdigest()
        rel = Path("manifests-v2/ollama.com/library/braz/latest")
        (p / "receitas/leve" / rel).parent.mkdir(parents=True)
        (p / "receitas/leve" / rel).write_text(soma)
        (p / "receitas/leve/blobs").mkdir()
        (p / "receitas/leve/blobs/config").write_text("{}")
        (p / "ollama.exe").write_text("")
        modelos = {"leve": {"nome": "Leve", "origem": "qwen3.5", "tamanho": len(self.dado), "soma": soma}, "completa": {"nome": "Completa", "origem": "qwen3", "tamanho": 5, "soma": "b" * 64}}
        self.ps = [mock.patch.multiple(ia_local, PASTA=p, PROGRAMA=p / "ollama.exe", BLOBS=p / "modelos/blobs", MANIFESTO=p / "modelos" / rel, MODELOS=modelos, iniciar=mock.DEFAULT, parar=mock.DEFAULT)]
        for q in self.ps:
            q.start()

    def tearDown(self):
        for q in self.ps:
            q.stop()
        self.t.cleanup()

    def test_continua_e_confere(self):
        ia_local.BLOBS.mkdir(parents=True)
        parcial = ia_local._blob("leve").with_suffix(".baixando")
        parcial.write_bytes(self.dado[:100])
        self.assertEqual(ia_local.modelo_pronto(), "")
        with mock.patch("urllib.request.urlopen", return_value=Resposta(self.dado[100:], 206)) as u:
            ia_local._baixar("leve")
        self.assertEqual(u.call_args.args[0].get_header("Range"), "bytes=100-")
        self.assertIn("/library/qwen3.5/blobs/", u.call_args.args[0].full_url)
        self.assertEqual(ia_local.modelo_pronto(), "leve")
        self.assertTrue((ia_local.BLOBS / "config").exists())
        self.assertFalse(parcial.exists())

    def test_danificado_nao_fica_pronto(self):
        with mock.patch("urllib.request.urlopen", return_value=Resposta(b"x" * len(self.dado))), self.assertRaises(ValueError):
            ia_local._baixar("leve")
        self.assertEqual(ia_local.modelo_pronto(), "")
        with mock.patch("urllib.request.urlopen", return_value=Resposta(self.dado[:50])), self.assertRaises(OSError):
            ia_local._baixar("leve")
        self.assertEqual(ia_local.modelo_pronto(), "")
        self.assertIn("baixando", ia_local.recado())

    def test_antiga_continua_valendo_e_troca_pela_nova(self):
        ia_local.BLOBS.mkdir(parents=True)
        ia_local.MANIFESTO.parent.mkdir(parents=True)
        ia_local.MANIFESTO.write_text("b" * 64)
        ia_local._blob("completa").write_bytes(b"velha")
        self.assertEqual(ia_local.modelo_pronto(), "completa")
        with mock.patch("urllib.request.urlopen", return_value=Resposta(self.dado)):
            ia_local._baixar("leve")
        self.assertEqual(ia_local.modelo_pronto(), "leve")
        self.assertFalse(ia_local._blob("completa").exists())  # devolve o espaço no disco

    def test_a_certa_para_cada_pc(self):
        for gb, qual in ((8, "completa"), (6, "completa"), (4, "leve"), (0, "leve")):
            with mock.patch.object(ia_local, "_placa_gb", return_value=gb), mock.patch.object(ia_local, "_indicado", ""):
                self.assertEqual(ia_local.indicado(), qual)

    def test_sem_receita_nem_comeca_a_baixar(self):
        with mock.patch("urllib.request.urlopen") as u, self.assertRaisesRegex(ValueError, "receita"):
            ia_local._baixar("completa")
        (ia_local.PASTA / "receitas/leve" / ia_local.MANIFESTO.relative_to(ia_local.PASTA / "modelos")).write_text("receita de outro modelo")
        with mock.patch("urllib.request.urlopen") as v, self.assertRaisesRegex(ValueError, "receita"):
            ia_local._baixar("leve")
        u.assert_not_called()
        v.assert_not_called()


class Atualizar(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        p = Path(self.t.name)
        (p / "braz.instalado").write_text("1.1.0")
        self.exe = b"instalador novo"
        self.ultima = {"tag_name": "v99.0.0", "body": "Novidades", "assets": [{"name": atualizar.ARQUIVO, "size": len(self.exe), "digest": "sha256:" + hashlib.sha256(self.exe).hexdigest(),
                                                                               "browser_download_url": atualizar.ORIGEM + "v99.0.0/" + atualizar.ARQUIVO}]}
        self.p = mock.patch.multiple(atualizar, INSTALADO=p, PASTA=p / "atualizacao")
        self.p.start()

    def tearDown(self):
        self.p.stop()
        self.t.cleanup()

    def rede(self, exe=None):
        return mock.patch.object(atualizar, "_abrir", side_effect=lambda url, espera=0: Resposta(json.dumps(self.ultima).encode() if url == atualizar.API else self.exe if exe is None else exe))

    def test_baixa_confere_e_instala(self):
        with self.rede():
            self.assertEqual(atualizar.verificar()["fase"], "pronta")
        with mock.patch("subprocess.Popen") as abre:
            self.assertTrue(atualizar.ao_abrir())
            self.assertIn("/atualizar", abre.call_args.args[0])
            self.assertFalse(atualizar.ao_abrir())  # acabou de falhar: abre normalmente
            aviso = atualizar.PASTA / "pronta.json"
            for vez, tenta in ((1, True), (3, False)):  # não tenta para sempre
                aviso.write_text(json.dumps({**json.loads(aviso.read_text()), "tentativas": vez, "quando": 0}))
                self.assertEqual(atualizar.ao_abrir(), tenta)
        with self.rede():
            atualizar.verificar()
        self.assertFalse(atualizar.ao_abrir())  # procurar de novo não zera a contagem
        dados.salvar_config({"atualizar_sozinho": False})
        self.assertFalse(atualizar.ao_abrir())
        dados.salvar_config({"atualizar_sozinho": True})

    def test_recusa_o_que_nao_confere(self):
        with self.rede(b"instalador ruim"):
            self.assertEqual(atualizar.verificar()["fase"], "erro")
        with self.rede():
            atualizar.verificar()
        (atualizar.PASTA / atualizar.ARQUIVO).write_bytes(b"trocado depois")
        with self.assertRaises(ValueError):
            atualizar.aplicar()
        self.ultima["assets"][0]["browser_download_url"] = "https://exemplo.com/x.exe"
        with self.rede():
            self.assertEqual(atualizar.verificar()["fase"], "erro")

    def test_ja_e_a_ultima(self):
        for tag in ("v1.0.0", "v" + atualizar.VERSAO, "teste"):
            self.ultima["tag_name"] = tag
            with self.rede():
                self.assertEqual(atualizar.verificar()["fase"], "em dia")
        self.assertLess(atualizar._numeros("v1.9.0"), atualizar._numeros("1.10.0"))


class Interromper(unittest.TestCase):
    """Chamar o Kon no meio de um pedido para tudo de verdade."""

    def depois(self, segundos, id_):
        t = threading.Timer(segundos, parada.parar, (id_,))
        t.start()
        self.addCleanup(t.cancel)

    def pede(self, faz, id_="p1"):
        import braz

        with mock.patch.object(braz, "_mensagem", side_effect=lambda corpo: faz()):
            comeco = time.time()
            return braz.mensagem({"texto": "faz algo", "pedido": id_}), time.time() - comeco

    def test_encerra_o_comando_em_andamento(self):
        alvo = Path(tempfile.mkdtemp()) / "nao_devia.txt"
        self.depois(2, "p1")
        r, tempo = self.pede(lambda: computador._powershell(f"Start-Sleep 12; Set-Content '{alvo}' x"))
        self.assertEqual(r["origem"], "parado")
        self.assertLess(tempo, 8)
        self.assertIn("interrompeu", dados.obter_conversa(r["conversa"])["mensagens"][-1]["texto"])
        self.assertFalse(alvo.exists())

    def test_nega_a_autorizacao_que_esperava(self):
        self.depois(0.3, "p2")

        def faz():
            try:
                computador.confirmar("Apagar", "x")
            except PermissionError as e:
                raise RuntimeError("negado") from e

        r, tempo = self.pede(faz, "p2")
        self.assertEqual(r["origem"], "parado")
        self.assertLess(tempo, 3)
        self.assertEqual(computador.andamento()["pendentes"], [])

    def test_ordem_que_chega_antes_e_nao_afeta_outros(self):
        parada.parar("p3")
        antes = len(dados.ler("tarefas"))

        def faz():
            return cerebro._executar("criar_tarefa", '{"texto": "não devia"}', cerebro.FERRAMENTAS)

        self.assertEqual(self.pede(faz, "p3")[0]["origem"], "parado")
        self.assertEqual(len(dados.ler("tarefas")), antes)
        self.assertEqual(self.pede(lambda: "ok", "p4")[0], "ok")
        self.assertFalse(parada.parou())

    def test_corta_a_ia(self):
        class Lenta(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_POST(self):
                time.sleep(6)

        s = HTTPServer(("127.0.0.1", 0), Lenta)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        import openai

        def cliente(_):
            return openai.OpenAI(api_key="x", base_url=f"http://127.0.0.1:{s.server_port}/v1")

        with mock.patch.object(cerebro, "candidatos", return_value=[("local", "braz")]), mock.patch.object(cerebro, "_cliente", side_effect=cliente):
            self.depois(0.5, "p5")
            r, tempo = self.pede(lambda: cerebro.responder("oi"), "p5")
        self.assertEqual(r["origem"], "parado")
        self.assertLess(tempo, 4)


class Rapidez(unittest.TestCase):
    """IA sempre carregada durante o uso, fora da placa durante jogos, e texto publicado enquanto é escrito."""

    def volta(self, carregada=False, jogando=False, parado=0, tomada=True, uso=0.0, provedor="local", quente=False):
        with mock.patch.object(cerebro, "modelos_locais", return_value={"local:braz": "braz"}), mock.patch.object(cerebro, "candidatos", return_value=[(provedor, "braz")]), \
                mock.patch.object(cerebro, "_jogando", return_value=jogando), mock.patch.object(cerebro, "_parado_ha", return_value=parado), mock.patch.object(cerebro, "_na_tomada", return_value=tomada), \
                mock.patch.object(cerebro, "_na_memoria", return_value=carregada), mock.patch.object(cerebro, "_quente", quente), \
                mock.patch.object(cerebro, "_ultimo_uso", uso), mock.patch.object(cerebro, "_carregar") as c, mock.patch.object(cerebro, "_esquentar") as e:
            cerebro.cuidar_da_ia()
            return [x.args[1] for x in c.call_args_list], e.call_count

    def test_quando_carregar_e_quando_soltar(self):
        dados.salvar_config({"modelo": "auto"})
        self.assertEqual(self.volta(), (["10m"], 1))
        self.assertEqual(self.volta(True, quente=True), (["10m"], 0))  # já aquecida: só renova
        self.assertEqual(self.volta(False, quente=True), (["10m"], 1))  # tinha saído da memória
        self.assertEqual(self.volta(True, jogando=True), ([0], 0))
        self.assertEqual(self.volta(False, jogando=True), ([], 0))
        self.assertEqual(self.volta(True, jogando=True, uso=time.time()), ([], 0))  # conversando durante o jogo
        self.assertEqual(self.volta(parado=4000), ([], 0))
        self.assertEqual(self.volta(tomada=False), ([], 0))
        self.assertEqual(self.volta(provedor="gemini"), ([], 0))
        dados.salvar_config({"ia_pronta": False})
        self.assertEqual(self.volta(), ([], 0))
        dados.salvar_config({"ia_pronta": True})
        self.assertIsInstance(cerebro._jogando(), bool)
        self.assertGreaterEqual(cerebro._parado_ha(), 0)

    def test_esquenta_com_o_mesmo_comeco_do_pedido_real(self):
        """Só adianta se as instruções e as ferramentas forem as mesmas: é isso que a IA reaproveita."""
        with mock.patch.object(cerebro, "_cliente") as c:
            cerebro._esquentar("braz")
            antes = c.return_value.chat.completions.create.call_args.kwargs
        with mock.patch.object(cerebro, "_cliente") as c, mock.patch.object(cerebro, "candidatos", return_value=[("local", "braz")]):
            c.return_value.chat.completions.create.return_value.choices = [mock.Mock(finish_reason="stop", message=mock.Mock(content="Oi", tool_calls=None))]
            cerebro.responder("oi")
            depois = c.return_value.chat.completions.create.call_args.kwargs
        self.assertEqual((antes["messages"][0], antes["tools"]), (depois["messages"][0], depois["tools"]))

    def pedacos(self, *deltas, fim="stop"):
        from openai.types.chat import ChatCompletionChunk

        for i, d in enumerate([*deltas, {}]):
            yield ChatCompletionChunk.model_validate({"id": "x", "created": 1, "model": "m", "object": "chat.completion.chunk",
                                                      "choices": [{"index": 0, "delta": d, "finish_reason": fim if i == len(deltas) else None}]})

    def cliente(self, *deltas, **k):
        from contextlib import nullcontext

        c = mock.Mock()
        c.chat.completions.create.return_value = nullcontext(self.pedacos(*deltas, **k))
        return c

    def test_escreve_ao_vivo(self):
        with parada.pedido("v1"):
            r = cerebro._escrever_ao_vivo(self.cliente({"content": " Oi."}, {"content": " Tudo bem?"}), {})
            self.assertEqual((r.message.content, r.finish_reason, parada.parcial("v1")), (" Oi. Tudo bem?", "stop", "Oi. Tudo bem?"))
            self.assertIsNone(r.message.tool_calls)
            t = lambda **f: {"tool_calls": [{"index": 0, **f}]}
            r = cerebro._escrever_ao_vivo(self.cliente(t(id="a", type="function", function={"name": "criar_tarefa", "arguments": '{"tex'}), t(function={"arguments": 'to": "x"}'}), fim="tool_calls"), {})
            self.assertEqual((r.message.tool_calls[0].function.name, r.message.tool_calls[0].function.arguments), ("criar_tarefa", '{"texto": "x"}'))
            parada.parar("v1")
            with self.assertRaises(parada.Parado):
                cerebro._escrever_ao_vivo(self.cliente({"content": "a"}), {})
        self.assertEqual(parada.parcial("v1"), "")

    def test_noticias_sem_texto_antes(self):
        t = {"tool_calls": [{"index": 0, "id": "a", "type": "function", "function": {"name": "mostrar_noticias", "arguments": "{}"}}]}
        lista = [{"titulo": "A", "resumo": "B"}] * 5
        for pergunta, resposta, voltas in (("o que rolou por aí", "Separei 5 notícias.", 1), ("o que rolou e que horas são", "Aqui estão. São dez.", 2)):
            c, falas = self.cliente(), []
            c.chat.completions.create.side_effect = [self.cliente(t, fim="tool_calls").chat.completions.create(), self.cliente({"content": "Aqui estão. São dez."}).chat.completions.create()]
            with mock.patch.object(servicos, "noticias", return_value=lista), mock.patch.object(parada, "publicar", side_effect=falas.append), parada.pedido("n1"):
                servicos.novo_pedido()
                r = cerebro._perguntar_compativel(c, "local", "braz", "", [], f"[Agora: quinta, 2026-12-24 10:00]\n{pergunta}", [], cerebro.FERRAMENTAS, 5, [])
                self.assertEqual(servicos.cartao()["tipo"], "noticias")
            self.assertEqual((r, falas, c.chat.completions.create.call_count), (resposta, [], voltas), pergunta)
        servicos.novo_pedido()

    def test_dia_da_semana_trocado_pela_ia(self):
        agora = datetime(2026, 12, 25, 14, 0)  # sexta-feira
        for texto, veio, fica in (
                ("cria um aviso pra sexta às 18h, futebol", "2027-01-02T18:00", "2027-01-01T18:00"), ("cria um aviso pra sexta às 18h, futebol", "2026-12-26T18:00", "2027-01-01T18:00"),
                ("cria um aviso sexta que vem às 18h", "2026-12-26T18:00", "2027-01-01T18:00"), ("sexta às 9h me lembra do dentista", "2026-12-26T09:00", "2027-01-01T09:00"),
                ("sexta que vem às 18h me lembra do futebol", "2026-12-25T18:00", "2027-01-01T18:00"), ("sexta às 9h me lembra do dentista", "2026-12-25T09:00", "2027-01-01T09:00"),
                ("quarta às 15h me lembra do dentista", "2026-12-25T15:00", "2026-12-30T15:00"), ("põe um aviso na quinta sobre o banco", "2026-12-30T09:00", "2026-12-31T09:00"),
                # aqui a IA pode estar certa: nada muda
                ("sexta às 18h me lembra do futebol", "2026-12-25T18:00", "2026-12-25T18:00"),
                ("quarta às 15h me lembra do dentista", "2026-12-30T15:00", "2026-12-30T15:00"), ("me avisa daqui a uma hora que quarta às 9 tem prova", "2026-12-25T15:00", "2026-12-25T15:00"), ("me avisa às 18h da prova de quarta", "2026-12-25T18:00", "2026-12-25T18:00"),
                ("um dia antes da prova de quarta me avisa às 18h", "2026-12-29T18:00", "2026-12-29T18:00"), ("amanhã às 9 me lembra da prova de segunda", "2026-12-26T09:00", "2026-12-26T09:00"),
                ("não me deixa esquecer da quinta parcela às 10h", "2026-12-30T10:00", "2026-12-30T10:00"), ("segunda ou terça às 9 me lembra", "2026-12-30T09:00", "2026-12-30T09:00")):
            pedido = cerebro._com_datas("[Agora: sexta-feira, 2026-12-25 14:00]\n" + texto, agora)
            self.assertEqual(json.loads(cerebro._acertar_dia(json.dumps({"texto": "x", "quando": veio}), pedido, agora)), {"texto": "x", "quando": fica}, texto)
        self.assertEqual(cerebro._acertar_dia('{"quando": "sexta"}', "[Agora]\nme lembra sexta", agora), '{"quando": "sexta"}')

    def test_disse_que_separou_noticias_sem_buscar(self):
        """A IA do PC copia "Separei 5 notícias" da conversa: aí o Kon busca, em vez de só falar."""
        lista = [{"titulo": "A", "resumo": "B"}] * 5
        for provedor, busca, resposta in (("local", {"return_value": lista}, "Separei 5 notícias."), ("local", {"side_effect": OSError("sem internet")}, "Não consegui buscar as notícias agora."), ("gemini", {"return_value": lista}, "Separei as principais notícias do momento.")):
            c = mock.Mock()
            c.chat.completions.create.return_value.choices = [mock.Mock(finish_reason="stop", message=mock.Mock(content="Separei as principais notícias do momento.", tool_calls=None))]
            servicos.novo_pedido()
            with mock.patch.object(servicos, "noticias", **busca):
                r = cerebro._perguntar_compativel(c, provedor, "kon", "", [], "[Agora: quinta, 2026-12-24 10:00]\nme atualiza do noticiário", [], cerebro.FERRAMENTAS, 5, [])
            self.assertEqual((r, bool(servicos.cartao())), (resposta, resposta == "Separei 5 notícias."))
        # quando o texto é da própria pessoa, ou outra ferramenta já resolveu o pedido, fica a resposta da IA
        for pedido, fala, feitas, busca in (("escreve que separei as notícias da viagem", "Separei as notícias da viagem.", [], False), ("avisa a Ana das notícias", "Separei as notícias para a Ana.", ["preparar_whatsapp: pronta"], False),
                                            ("como se escreve notícia?", "Uma notícia boa diz: aqui estão as notícias.", [], False), ("abre o noticiário", "Claro! Aqui estão as principais notícias.", [], True), ("mostra o jornal", "Estou lendo as notícias do dia.", [], True)):
            c = mock.Mock()
            c.chat.completions.create.return_value.choices = [mock.Mock(finish_reason="stop", message=mock.Mock(content=fala, tool_calls=None))]
            servicos.novo_pedido()
            with mock.patch.object(servicos, "noticias", return_value=lista):
                r = cerebro._perguntar_compativel(c, "local", "kon", "", [], "[Agora: quinta, 2026-12-24 10:00]\n" + pedido, [], cerebro.FERRAMENTAS, 5, feitas)
            self.assertEqual((r, bool(servicos.cartao())), ("Separei 5 notícias.", True) if busca else (fala, False), pedido)
        servicos.novo_pedido()

    def test_frase_das_noticias_nao_e_falada_antes_dos_cartoes(self):
        for pedido, fala, publica in (("me atualiza", "Aqui estão as principais notícias do momento: a primeira é. ", False), ("escreve um texto", "Aqui estão as notícias. ", True), ("oi", "Oi! Tudo bem? ", True)):
            partes, publicado = [mock.Mock(choices=[mock.Mock(finish_reason=None, delta=mock.Mock(content=p + " ", tool_calls=None))]) for p in fala.split()], []
            c = mock.MagicMock()
            c.chat.completions.create.return_value.__enter__.return_value = partes
            servicos.novo_pedido()
            with mock.patch.object(parada, "publicar", publicado.append):
                cerebro._escrever_ao_vivo(c, {}, "[Agora: quinta, 2026-12-24 10:00]\n" + pedido)
            self.assertEqual(any("notícias" in p or "bem?" in p for p in publicado), publica, pedido)

    def test_abre_sem_esperar_as_bibliotecas_da_ia(self):
        r = subprocess.run([sys.executable, "-c", "import sys, braz, cerebro; print(sorted({'anthropic', 'openai'} & set(sys.modules)))"], capture_output=True, text=True, cwd=Path(__file__).parent)
        self.assertEqual(r.stdout.strip(), "[]", r.stderr)

    def test_ferramentas_iguais_as_da_biblioteca_do_claude(self):
        """O que a IA recebe não pode mudar em nada, nem na ordem: é isso que ela reaproveita."""
        from anthropic import beta_tool as da_biblioteca

        todas = [f for m in (cerebro, computador) for f in vars(m).values() if isinstance(f, ferramentas.Ferramenta)]
        self.assertGreaterEqual(len(todas), 40)
        for f in todas:
            r = da_biblioteca(f.func)
            self.assertEqual(json.dumps([f.name, f.description, f.input_schema]), json.dumps([r.name, r.description, r.input_schema]))
        prontas = cerebro.para_claude([*todas, {"type": "web_search"}])
        self.assertEqual([type(p) for p in prontas], [type(da_biblioteca(todas[0].func))] * len(todas) + [dict])

    def test_escondido_nao_anima(self):
        """Uma animação sem fim em um cartão escondido gasta o processador o dia inteiro."""
        css = (Path(__file__).parent / "web" / "estilo.css").read_text(encoding="utf-8")
        self.assertIn(".v:not(.on) *,.v:not(.on) ::before,.v:not(.on) ::after{animation:none!important}", css)

    def test_qual_ia_do_pc_vem_primeiro(self):
        self.assertEqual(sorted(["qwen3:8b", "braz:latest", "bonsai-2:9b", "kon:latest"], key=cerebro._preferencia), ["kon:latest", "braz:latest", "qwen3:8b", "bonsai-2:9b"])

    def test_datas_a_vista_e_menos_sorteio(self):
        pedido = "[Agora: sexta-feira, 2026-12-25 10:00]\nme lembra segunda às 9"
        com = cerebro._com_datas(pedido, datetime(2026, 12, 25))
        self.assertTrue(com.startswith(pedido + "\n[Datas: sábado é 2026-12-26, "))
        self.assertIn("segunda-feira é 2026-12-28", com)
        self.assertEqual(cerebro._com_datas("[Agora: sexta-feira, 2026-12-25 10:00]\noi", datetime(2026, 12, 25)), "[Agora: sexta-feira, 2026-12-25 10:00]\noi")  # o dia do cabeçalho não conta
        for texto, quer in (("qual a diferença entre a quarta e a quinta série?", False), ("o que foi a segunda guerra?", False), ("me lembra quinta de pagar a luz", True), ("na segunda às 9 tenho dentista", True), ("vai chover na terça?", True),
                            ("anota o churrasco de domingo", True), ("quanto tempo durou a segunda guerra?", False), ("quanto é a terça parte de 90?", False), ("tenho médico na quinta às oito, cria um aviso", True),
                            ("cria um compromisso na quarta às onze", True), ("o que eu tenho na quinta?", True), ("segunda preciso ir ao banco", True), ("a reunião ficou pra sexta", True)):
            self.assertEqual("[Datas:" in cerebro._com_datas("[Agora: sexta-feira, 2026-12-25 10:00]\n" + texto, datetime(2026, 12, 25)), quer, texto)
        for provedor, tem in (("local", True), ("gemini", False)):
            c = mock.Mock()
            c.chat.completions.create.return_value.choices = [mock.Mock(finish_reason="stop", message=mock.Mock(content="Oi", tool_calls=None))]
            cerebro._perguntar_compativel(c, provedor, "m", "", [], pedido, [], cerebro.FERRAMENTAS, 1, [])
            k = c.chat.completions.create.call_args.kwargs
            self.assertEqual(("[Datas:" in k["messages"][-1]["content"], k.get("temperature") == 0.3), (tem, tem))


if __name__ == "__main__":
    unittest.main()
