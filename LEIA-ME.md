# Assistente Kon

Assistente pessoal de voz para Windows, em português. Para abrir, dê dois cliques em **Abrir Assistente Kon.bat**.
Precisa de Python 3 e do Microsoft Edge.

O Kon fica em uma ilha no alto da tela principal, sempre por cima. Clique nela ou aperte **Ctrl+Alt+B** para falar.
As setas abrem o painel completo; **Esc** recolhe. Na primeira vez, clique em Permitir no aviso do microfone, no canto esquerdo.

## O que dizer

Sem chave de API, direto no computador:

- "Me lembre de ligar para a mãe amanhã às 7" ou "...todo dia às oito da noite"
- "Meus lembretes", "Que horas são?", "Que dia é hoje?"
- "Abrir Excel", "Abrir pasta downloads", "Abra globo.com"
- "Volume em 40%", "Aumenta o som", "Mudo", "Brilho em 70%"
- "Pausa a música", "Próxima música"
- "Tira um print", "Bloqueia o computador"
- "Pesquise receita de pão no Google", "Toca Djavan", "Toca a minha preferida"
- "Como está o clima em Vitória?" (a primeira cidade fica guardada), "Notícias"
- "Adiciona tarefa pagar a luz", "Minhas tarefas", "Concluir tarefa pagar a luz"
- "Timer de 10 minutos", "Cria hábito ler", "Guarde que sou vegetariano"
- "Quanto está o dólar?", "100 euros em reais", "Quanto é 15% de 230?"
- "Traduz para inglês bom dia", "Notícias sobre tecnologia", "Modo foco 25"
- "Abre meu último download", "Procura o arquivo relatório", "Tenho e-mail novo?"
- "Abre" e o nome de um atalho que você ensinou em Funções
- "Cria uma imagem de um gato astronauta", "Baixa o vídeo" e o link
- "Lê minhas mensagens", "Responde a Ana dizendo já estou indo", "Tranca o Kon"
- "Meu PC está lento, verifica aí", "Gravar tela", "Modo Kon"
- O nome de uma rotina sua, criada em Rotinas

Com uma chave de API em Configurações (Gemini e Groq têm plano grátis; Claude e ChatGPT são pagos) ou com o Ollama instalado no PC: perguntas e conversa, busca na web e PDF (só Claude e ChatGPT), leitura de fotos e textos,
"que erro é esse na minha tela?", mensagens prontas no WhatsApp e memória sobre você.

## O robozinho

Em **Meu Kon** você muda cores, olhos, acessório e tamanho. Clique várias vezes nele e veja o que acontece. Dá para arrastá-lo
para fora da ilha; ele volta sozinho pela escada.

## Conexões

- **WhatsApp:** lê as mensagens pelas notificações do Windows. Se o WhatsApp estiver aberto na tela ou com as notificações
  desligadas, a mensagem não aparece no Kon. A resposta fica pronta e quem envia é você.
- **Celular:** pelo Telegram, com um bot seu. Só o celular que mandou o código é atendido. O Acesso completo não funciona por lá.
- **Home Assistant, Notion, GitHub e Zapier:** cada um pede uma chave da sua conta, cifrada pelo Windows.

## Tranca

Crie um PIN em Configurações. Se esquecer, feche o Kon e apague `trava.json` e `trava.anterior.json` da pasta de dados. Por isso
a tranca protege o uso do Kon, mas não de quem já usa a sua conta do Windows.

## Acesso completo

A chave **Acesso completo**, na barra lateral, vem desligada e precisa de uma chave de API. Ligada, você pode pedir coisas como:

- "Crie uma pasta Viagem nos documentos com um arquivo de lista de compras"
- "Organize os PDFs dos meus downloads em uma pasta"
- "Quanto espaço livre eu tenho no disco?"
- "Instale o VLC", "Feche o Excel"

Apagar (vai para a Lixeira), substituir arquivos, abrir programas e executar comandos esperam o seu clique em Permitir.
Desligar a chave bloqueia as próximas ações na hora. Tudo fica registrado em `%USERPROFILE%\.assistente-braz\dados\atividades.log`.
O Kon não usa permissões de administrador e não move o mouse nem clica em outros programas.

## Bom saber

- Lembretes tocam enquanto o Kon estiver ativo, mesmo com a ilha escondida. Depois de reiniciar o PC, abra o Kon
  de novo; os atrasados aparecem na hora.
- No WhatsApp ele deixa a mensagem pronta, e quem envia é você.
- A sua voz é entendida dentro do PC, com um pacote de português de uns 130 MB que o Edge baixa uma vez. Enquanto o pacote não estiver
  pronto, o Kon usa o serviço de voz da Microsoft pela internet, e com "Atender quando eu disser Kon" ligado o áudio vai para lá continuamente. Vem desligado.
- A voz "Antônio", usada ao ler as respostas, é da Microsoft e funciona pela internet: o texto lido em voz alta vai para lá. Dá para trocar em Configurações.
- Perguntas, anexos e a imagem da tela (só quando você pede) vão para a IA escolhida em Configurações: Claude, ChatGPT, Gemini ou Groq. Com o Ollama, nada sai do PC.
- Clima: a cidade vai para open-meteo.com. Notícias: vêm do g1. Músicas: o nome vai para o DuckDuckGo e abre no YouTube.
- A verificação do PC só mede; não apaga nem muda nada.
- No automático grátis, o Kon tenta o Gemini e, se ele chegar no limite, o Groq. No plano grátis do Gemini, o Google pode usar
  o que você envia para melhorar os produtos dele.
- IA do PC: o Ollama roda o modelo `kon` (Qwen3.5 4B, uns 3 GB da placa de vídeo), sem limite e sem custo. Se ele não existir, vale o antigo `braz` (Qwen3 8B, uns 6 GB).
  A placa é liberada alguns minutos depois do último uso. Para refazer o modelo: `ollama pull qwen3.5:4b-q4_K_M` e depois criar `kon` com `num_ctx 8192`,
  usando só a primeira linha `FROM` de `ollama show --modelfile qwen3.5:4b-q4_K_M` (a segunda é a parte de imagens, que o Kon não usa) e as linhas `RENDERER` e `PARSER`.
- E-mail: só leitura, com senha de app cifrada pelo Windows. O texto vai para a IA apenas quando você pede para ela ler.
- Cotações: awesomeapi.com.br. Tradução: a frase vai para mymemory.translated.net.
- Imagens: a descrição vai para pollinations.ai e a imagem fica em Imagens, na pasta Kon.
- Telegram: o que você escreve ao bot, as respostas e os lembretes passam pelos servidores do Telegram.
- Baixar vídeos: use para vídeos seus ou que você tem autorização para baixar; YouTube e Instagram restringem isso nas regras deles.
- Gaveta: guarda cópias em `%USERPROFILE%\.assistente-braz\dados\gaveta`. Gravações: pasta Vídeos, em Kon.
- Copiados vem desligado e guarda os textos só enquanto o Kon está aberto.
- Seus dados ficam em `%USERPROFILE%\.assistente-braz`. A chave é cifrada pelo Windows. Apagar essa pasta remove tudo.

## Arquivos

`braz.py` servidor local e lembretes · `comandos.py` frases em português · `acoes.py` ações no Windows ·
`computador.py` acesso completo · `cerebro.py` conversa com a IA · `ia_local.py` IA que vem com o Kon instalado · `ferramentas.py` o que a IA pode acionar · `dados.py` armazenamento · `servicos.py` clima, notícias, música e copiados · `extras.py` cotações, contas, tradução, arquivos, gaveta, atalhos, gravação e e-mail · `conexoes.py` WhatsApp, Telegram, casa, Notion, GitHub, Zapier, imagens, vídeos e tranca · `saude.py` verificação do PC · `janela.py` ilha flutuante · `web/` interface · `testes.py` testes
