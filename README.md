# Assistente Kon

Um robozinho que mora no alto da tela do Windows, conversa em português e faz coisas no computador. A inteligência roda no seu próprio PC: sem conta, sem chave e sem limite de uso.

![Página Meu Kon](imagens/meu-kon.png)

## Baixar

**[Baixar o instalador](../../releases/latest/download/Instalar-Assistente-Braz.exe)** (80 MB)

Abra o arquivo e clique em **Instalar**. O Windows pode avisar que não conhece o programa, porque ele não tem assinatura digital. O código está todo aqui para quem quiser conferir. Para continuar: **Mais informações** e **Executar assim mesmo**.

Na primeira vez, o Kon escolhe e baixa sozinho a inteligência certa para o seu PC. O resto do app já funciona enquanto isso.

| | Leve | Completa |
|---|---|---|
| Para quem | PC sem placa de vídeo dedicada, 8 GB de memória | Placa de vídeo de 6 GB ou mais |
| Download | 2,5 GB | 2,6 GB |
| Modelo | Qwen3 4B | Qwen3.5 4B |

Dá para trocar depois, em Configurações. Quem já tinha a Completa antiga (Qwen3 8B, 5,2 GB) continua com ela até escolher trocar em **Configurações > Inteligência**. Precisa de Windows 10 ou 11 de 64 bits com o Microsoft Edge.

Enquanto você usa o PC, a inteligência fica carregada para responder em segundos: a Completa ocupa cerca de 3 GB da placa de vídeo. Ela sai sozinha quando um jogo abre em tela cheia, e dá para desligar isso em **Configurações > Inteligência**.

## Atualizações

Até a versão 1.3.1 ele se chamava Assistente Braz. O arquivo do instalador, a pasta de dados e este endereço continuam com o nome antigo, para a atualização automática funcionar.

O Kon procura versões novas aqui no GitHub, baixa, confere a assinatura do arquivo e troca na próxima vez que abrir. Suas conversas e a inteligência continuam no lugar. Para atualizar na hora ou desligar isso: **Configurações > Atualizações**.

## O que ele faz

- Conversa por texto ou por voz: Ctrl+Alt+B ou dizendo "Kon" (ligue em Configurações > Voz)
- Pode ser interrompido: diga "Kon" enquanto ele trabalha ou fala, e ele para e ouve você
- Música, volume, clima, notícias, cotações, contas e tradução
- Tarefas, lembretes, hábitos, timers, rotinas e memória
- Grava a tela, cria imagens, guarda arquivos na gaveta e verifica a saúde do PC
- Conexões opcionais: WhatsApp (só leitura, pelas notificações), Telegram, e-mail, Home Assistant, Notion, GitHub e Zapier
- Robozinho com cores, olhos, acessórios e muitas caras

![Menu em setores](imagens/menu.png)
![Expressões do robozinho](imagens/expressoes.png)
![Funções](imagens/funcoes.png)
![Conexões](imagens/conexoes.png)

## Privacidade

- O que você conversa com a IA do PC é processado no seu computador, e os dados ficam em `%USERPROFILE%\.assistente-braz`.
- A sua fala é entendida dentro do PC, com um pacote de português de uns 130 MB que o Edge baixa depois do seu primeiro clique. Enquanto o pacote não estiver pronto, o som do microfone vai para o serviço de voz da Microsoft, e com o chamado "Kon" ligado isso é contínuo. O chamado vem desligado.
- A voz do Kon é a "Antônio", da Microsoft, que funciona pela internet: o texto das respostas lidas em voz alta vai para lá. Dá para trocar por uma voz do Windows em Configurações.
- Para se atualizar, o Kon consulta o GitHub. A inteligência vem do repositório oficial do Ollama.
- Clima, notícias, cotações, tradução, imagens e música consultam serviços da internet. A lista está em [LEIA-ME.md](LEIA-ME.md).
- O **Acesso completo** ao computador vem desligado. Ligado, ações arriscadas pedem o seu clique.

## Limites

A IA é básica: erra bastante em cultura geral, não sabe de notícias recentes e não vê imagens. Não use para decisões importantes. Se quiser respostas melhores, dá para colocar uma chave do Gemini, Groq, Claude ou ChatGPT em Configurações.

## Rodar pelo código

Com Python 3.13 instalado, abra `Abrir Assistente Kon.bat`. Para a IA local, instale o [Ollama](https://ollama.com) e um modelo. Testes: `python testes.py`. Para montar o instalador: `python instalador/montar.py`.

## Componentes de terceiros

Python (PSF), Ollama e llama.cpp (MIT), Qwen3 e Qwen3.5 da Alibaba Cloud (Apache 2.0) e as bibliotecas de `requirements.txt`. As licenças vão junto no instalador, na pasta `licencas`. O mapa do Brasil usa a malha do IBGE.
