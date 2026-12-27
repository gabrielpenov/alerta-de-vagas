# Alerta de vagas

[![Testes](https://github.com/gabrielpenov/alerta-de-vagas/actions/workflows/testes.yml/badge.svg)](https://github.com/gabrielpenov/alerta-de-vagas/actions/workflows/testes.yml)

**Página com as vagas encontradas:** https://gabrielpenov.github.io/alerta-de-vagas/

Script em Python que procura vagas de entrada em bancos e empresas grandes do Brasil e avisa no Telegram só quando aparece vaga nova. Roda sozinho de hora em hora pelo GitHub Actions.

## Por que eu fiz

Procurar vaga de estágio e júnior é entrar todo dia em dezenas de sites de carreira. Este projeto faz essa ronda por mim e me avisa no celular. Também foi o meu jeito de praticar Python com um problema real: APIs, JSON, filtros e automação.

## O que ele faz

1. **Busca** as vagas de 116 empresas: 60 do Brasil (Itaú, Santander, BTG, XP, Nubank, C6, Inter, Sicredi, PagBank, Porto, RD Saúde, iFood, UOL e outras) e 56 internacionais que contratam remoto (Canonical, GitLab, Cloudflare, Datadog, Metabase, ConsenSys, OpenAI, Supabase e outras), além do Himalayas, um site só de vagas remotas em 6 sistemas de vagas: Greenhouse, Gupy, Lever, Ashby, SmartRecruiters e Workday.
2. **Filtra** por perfil. Cada perfil tem um nível e uma área:
   - **TI:** estágio, trainee ou júnior em software, dados, infraestrutura, cloud etc.
   - **Design:** júnior ou pleno em design, motion, UX/UI.
   - **Internacional:** estágio ou júnior em TI, 100% remoto, em empresa de fora que aceite quem está na Europa, na América Latina ou no mundo todo.
   - **Design internacional:** design, motion e UX/UI júnior ou pleno, com as mesmas regras de remoto. Como vaga em inglês raramente diz "pleno", aceita título sem nível e recusa senior, lead, head, director e manager.

   Os perfis TI e Design só pegam vagas no Brasil. Os internacionais só pegam vagas remotas de fora, então a mesma vaga nunca aparece duas vezes.
3. **Avisa só as novas.** Cada vaga avisada vira uma linha num banco **SQLite** (`vagas.db`). Antes de avisar, o script consulta o banco com `SELECT ... WHERE chave = ?`. Se a consulta voltar vazia, a vaga é nova: ele avisa e grava com `INSERT`.

## Como rodar no computador

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python vagas.py
```

Sem o Telegram configurado, ele só mostra as vagas na tela.

## Configurar o Telegram

1. No Telegram, fale com o **@BotFather**, mande `/newbot` e siga os passos. Ele te dá o **token** do bot, que é a senha dele, então não mostre pra ninguém.
2. Mande qualquer mensagem pro seu bot novo.
3. Abra `https://api.telegram.org/bot<SEU_TOKEN>/getUpdates` no navegador e procure `"chat":{"id": ...}`. Esse número é o seu **chat id**.
4. Pra testar no computador:
   ```bash
   export TELEGRAM_TOKEN="seu token"
   export TELEGRAM_CHAT_ID="seu chat id"
   .venv/bin/python vagas.py
   ```

### Como as mensagens chegam

Cada perfil começa com uma mensagem de resumo ("💻 TI: 9 vagas novas em 8 empresas"). Depois vem **uma mensagem por empresa**, com as vagas dela juntas. O emoji no começo diz de qual perfil é: 💻 TI, 🎨 Design, 🌎💻 Internacional e 🌎🎨 Design internacional (dá pra trocar no campo `icone` do `perfis.json`). As vagas do Himalayas vêm num bloco só, com o nome da empresa na frente de cada vaga.

Cada empresa é gravada no banco assim que a mensagem dela chega. Se o Telegram falhar no meio, só as que faltaram são mandadas na próxima rodada. Entre uma mensagem e outra o script espera 1 segundo, pro Telegram não achar que é spam.

As vagas internacionais podem ir pra um chat separado, se você cadastrar `TELEGRAM_CHAT_ID_INTERNACIONAL`. Sem isso, vão pro seu chat.

O perfil de Design pode avisar outra pessoa. Ela manda uma mensagem pro bot, você pega o chat id dela do mesmo jeito e coloca em `TELEGRAM_CHAT_ID_DESIGN`. Sem essa variável, os avisos de design vão pro seu chat.

## Rodar sozinho (GitHub Actions)

O arquivo `.github/workflows/vagas.yml` roda o script de hora em hora, das 7h17 às 21h17 (horário de Brasília). O minuto quebrado é de propósito: na hora cheia o GitHub fica sobrecarregado e costuma pular rodadas agendadas. Ele também salva o `vagas.db` de volta no repositório.

No GitHub, vá em **Settings > Secrets and variables > Actions** e crie os secrets `TELEGRAM_TOKEN`, `TELEGRAM_CHAT_ID` e, se quiser, `TELEGRAM_CHAT_ID_DESIGN`. Pra testar sem esperar a próxima hora, use o botão **Run workflow** na aba **Actions**.

## Nota de compatibilidade com IA (opcional, desligada)

O script já sabe pedir pro Claude uma nota de 0 a 10 de quanto cada vaga nova combina com o perfil. As vagas que mais combinam vêm primeiro no aviso, com uma frase explicando a nota.

A IA compara dois lados:

- **Quem procura:** o texto `"sobre"` do perfil (em `perfis.json`) e, nos perfis com `"usa_curriculo": true`, o currículo.
- **A vaga:** título, empresa, local e a descrição completa. A descrição só é buscada pras vagas novas e com a IA ligada. A exceção é o Santander (Workday), que vai só pelo título.

O currículo **não fica no repositório**, que é público. No computador ele é o arquivo `curriculo.txt` (o `.gitignore` segura) e no GitHub é o secret `CURRICULO`. Deixe contato e documentos de fora: a IA não precisa deles. A frase que explica a nota vai **só pro Telegram**: o site, os logs e o `vagas.db` são públicos e guardam só o número.

**Está desligada e não custa nada.** Sem chave da Anthropic, o script só avisa "IA desligada" e segue sem nota. A API do Claude é paga à parte, com crédito pré-pago no Console da Anthropic. Pra ligar:

1. Crie uma chave em [console.anthropic.com](https://console.anthropic.com) e coloque crédito.
2. Cadastre a chave no GitHub:
   ```bash
   gh secret set ANTHROPIC_API_KEY
   ```
   E, se quiser a comparação com o currículo:
   ```bash
   gh secret set CURRICULO < curriculo.txt
   ```
3. Pronto: o modelo já é o `claude-haiku-5-5` (em `MODELO_IA`, no `vagas.py`), que custa centavos por mês aqui.

Pra não ter surpresa: coloque **crédito pré-pago com a recarga automática desligada**. Quando o saldo acaba, a API só recusa os pedidos, sem cobrar mais nada. Dá também pra pôr um limite de gasto mensal em **Spend limits**, no Console.

## Página das vagas

O `pagina.py` gera o `docs/index.html` a partir do banco, com busca e filtro por perfil. O GitHub Pages publica essa pasta, e a página se atualiza sozinha a cada rodada que acha vaga nova.

## Resumo semanal

Todo domingo às 10h, o `resumo.py` manda no Telegram quantas vagas apareceram na semana e quais empresas mais abriram vaga. São consultas SQL com `GROUP BY` e `COUNT` no `vagas.db`. Pra mandar um resumo na hora:

```bash
gh workflow run "Resumo semanal"
```

## Testes

Os testes ficam em `tests/` e conferem os filtros, o banco, a divisão das mensagens do Telegram, o resumo e a página. Eles não acessam a internet nem gastam nada: onde o script chamaria um site ou a IA, o teste usa uma resposta de mentira. Rodam sozinhos no GitHub a cada mudança no código, ou na mão:

```bash
.venv/bin/pip install pytest
.venv/bin/python -m pytest
```

## Consultar o banco

O `vagas.db` guarda empresa, título, local, link e a data em que cada vaga foi avisada. Dá pra fazer perguntas pra ele em SQL:

```bash
sqlite3 vagas.db "SELECT empresa, COUNT(*) FROM vagas GROUP BY empresa ORDER BY 2 DESC"
sqlite3 vagas.db "SELECT titulo, link FROM vagas WHERE empresa = 'Itaú'"
```

## Adicionar uma empresa ou mudar um perfil

As empresas ficam no `empresas.json`, uma por linha e separadas por grupo. Pra adicionar uma, copie uma linha e troque os dados:

```json
{"nome": "Nome da empresa", "fonte": "greenhouse", "id": "nome-no-greenhouse"},
```

O `id` é o pedaço do endereço de carreiras. Por exemplo, `boards.greenhouse.io/`**`btgpactual`** ou **`vemproitau`**`.gupy.io`.

Os perfis (nível, área, lugar) ficam no `perfis.json`. Os dois arquivos começam com um `_ajuda` explicando cada campo, e os testes conferem se eles continuam válidos.

## Manutenção automática

- **Fonte quebrada:** se uma empresa der erro 3 rodadas seguidas (porque o site mudou, por exemplo), o bot avisa no Telegram uma vez, e avisa de novo quando ela voltar a funcionar. A contagem fica na tabela `falhas` do banco.
- **Vaga fechada:** a cada rodada, cada empresa devolve a lista das vagas abertas. Vaga que sumiu dessa lista ganha a data em `fechada_em` e sai da página. Ela não é apagada, porque o banco precisa lembrar dela pra não avisar de novo. Se a vaga voltar a aparecer, reabre. O resumo de domingo conta quantas fecharam e quantos dias, em média, elas ficaram abertas. O Himalayas fica de fora dessa conta, porque o script só lê as vagas mais novas dele.
- **Vaga repetida:** o Himalayas junta vagas de muitas empresas, então a mesma vaga pode chegar pelo site da empresa e pelo Himalayas. O script compara empresa e título e avisa só uma vez.

## Próximos passos

- [x] Trocar o `vagas_vistas.json` por um banco SQLite
- [x] Usar IA pra dar uma nota de quanto cada vaga combina comigo (pronto, falta ligar)
