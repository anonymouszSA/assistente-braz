# Assistente Braz

Um robozinho que mora no alto da tela do Windows, conversa em português e faz coisas no computador. A inteligência roda no seu próprio PC: sem conta, sem chave e sem limite de uso.

![Página Meu Braz](imagens/meu-braz.png)

## Baixar

**[Baixar o instalador](../../releases/latest/download/Instalar-Assistente-Braz.exe)** (78 MB)

Abra o arquivo e clique em **Instalar**. O Windows pode avisar que não conhece o programa, porque ele não tem assinatura digital. O código está todo aqui para quem quiser conferir. Para continuar: **Mais informações** e **Executar assim mesmo**.

Na primeira vez, o Braz escolhe e baixa sozinho a inteligência certa para o seu PC. O resto do app já funciona enquanto isso.

| | Leve | Completa |
|---|---|---|
| Para quem | PC simples, 8 GB de memória | Placa de vídeo de 8 GB e 16 GB de memória |
| Download | 2,5 GB | 5,2 GB |
| Modelo | Qwen3 4B | Qwen3 8B |

Dá para trocar depois, em Configurações. Precisa de Windows 10 ou 11 de 64 bits com o Microsoft Edge.

Enquanto você usa o PC, a inteligência fica carregada para responder em segundos: a Completa ocupa cerca de 6 GB da placa de vídeo. Ela sai sozinha quando um jogo abre em tela cheia, e dá para desligar isso em **Configurações > Inteligência**.

## Atualizações

O Braz procura versões novas aqui no GitHub, baixa, confere a assinatura do arquivo e troca na próxima vez que abrir. Suas conversas e a inteligência continuam no lugar. Para atualizar na hora ou desligar isso: **Configurações > Atualizações**.

## O que ele faz

- Conversa por texto ou por voz: Ctrl+Alt+B ou "E aí, Braz" (ligue em Configurações > Voz)
- Pode ser interrompido: chame "E aí, Braz" enquanto ele trabalha ou fala, e ele para e ouve você
- Música, volume, clima, notícias, cotações, contas e tradução
- Tarefas, lembretes, hábitos, timers, rotinas e memória
- Grava a tela, cria imagens, guarda arquivos na gaveta e verifica a saúde do PC
- Conexões opcionais: WhatsApp (só leitura, pelas notificações), Telegram, e-mail, Home Assistant, Notion, GitHub e Zapier
- Robozinho com cores, olhos, acessórios e muitas caras

![Expressões do robozinho](imagens/expressoes.png)
![Funções](imagens/funcoes.png)
![Conexões](imagens/conexoes.png)

## Privacidade

- O que você conversa com a IA do PC é processado no seu computador, e os dados ficam em `%USERPROFILE%\.assistente-braz`.
- A voz usa o reconhecimento da Microsoft, pelo Edge. Com o chamado "E aí, Braz" ligado, o som do microfone vai para lá continuamente. Vem desligado.
- Para se atualizar, o Braz consulta o GitHub. A inteligência vem do repositório oficial do Ollama.
- Clima, notícias, cotações, tradução, imagens e música consultam serviços da internet. A lista está em [LEIA-ME.md](LEIA-ME.md).
- O **Acesso completo** ao computador vem desligado. Ligado, ações arriscadas pedem o seu clique.

## Limites

A IA é básica: erra, não sabe de notícias recentes e não vê imagens. Não use para decisões importantes. Se quiser respostas melhores, dá para colocar uma chave do Gemini, Groq, Claude ou ChatGPT em Configurações.

## Rodar pelo código

Com Python 3.13 instalado, abra `Abrir Assistente Braz.bat`. Para a IA local, instale o [Ollama](https://ollama.com) e um modelo. Testes: `python testes.py`. Para montar o instalador: `python instalador/montar.py`.

## Componentes de terceiros

Python (PSF), Ollama e llama.cpp (MIT), Qwen3 da Alibaba Cloud (Apache 2.0) e as bibliotecas de `requirements.txt`. As licenças vão junto no instalador, na pasta `licencas`. O mapa do Brasil usa a malha do IBGE.
