import json
import os
import re
import sqlite3
import time
from datetime import datetime
import requests

# Cada empresa é uma ficha: o nome pra mostrar, o sistema de vagas que
# ela usa ("fonte") e o identificador dela nesse sistema.
empresas = [
    # Bancos
    {"nome": "Itaú", "fonte": "gupy", "id": "vemproitau"},
    # O Santander bloqueia as máquinas do GitHub (erro 429), então ele só
    # roda quando você roda o script no seu computador.
    {"nome": "Santander", "fonte": "workday", "id": "santander", "so_no_computador": True},
    {"nome": "BTG Pactual", "fonte": "greenhouse", "id": "btgpactual"},
    {"nome": "XP", "fonte": "greenhouse", "id": "xpinc"},
    {"nome": "C6 Bank", "fonte": "greenhouse", "id": "c6bank"},
    {"nome": "Inter", "fonte": "greenhouse", "id": "inter"},
    {"nome": "Banco Pan", "fonte": "greenhouse", "id": "bancopan"},
    {"nome": "Banco BV", "fonte": "lever", "id": "bv"},
    {"nome": "Nubank", "fonte": "ashby", "id": "nubank"},
    {"nome": "Sicredi", "fonte": "gupy", "id": "sicredi"},
    {"nome": "PagBank", "fonte": "gupy", "id": "pagseguro"},
    {"nome": "Creditas", "fonte": "gupy", "id": "creditas"},
    # Pagamentos e fintechs
    {"nome": "Getnet", "fonte": "greenhouse", "id": "getnet"},
    {"nome": "Stone", "fonte": "greenhouse", "id": "stone"},
    {"nome": "EBANX", "fonte": "greenhouse", "id": "ebanx"},
    {"nome": "Neon", "fonte": "lever", "id": "neon"},
    {"nome": "Serasa Experian", "fonte": "smartrecruiters", "id": "experian"},
    # Tecnologia e outras grandes
    {"nome": "iFood", "fonte": "greenhouse", "id": "ifoodcarreiras"},
    {"nome": "QuintoAndar", "fonte": "greenhouse", "id": "quintoandar"},
    {"nome": "VTEX", "fonte": "greenhouse", "id": "vtex"},
    {"nome": "Wildlife", "fonte": "greenhouse", "id": "wildlifestudios"},
    {"nome": "CI&T", "fonte": "lever", "id": "ciandt"},
    {"nome": "Localiza", "fonte": "gupy", "id": "localiza"},
    {"nome": "Ambev", "fonte": "gupy", "id": "ambev"},
    {"nome": "Wellhub (Gympass)", "fonte": "greenhouse", "id": "gympass"},
    {"nome": "Globo", "fonte": "gupy", "id": "globo"},
    {"nome": "Grupo Boticário", "fonte": "gupy", "id": "grupoboticario"},
    {"nome": "Vivo", "fonte": "gupy", "id": "vivo"},
    {"nome": "Stefanini", "fonte": "gupy", "id": "stefanini"},
    {"nome": "Renner", "fonte": "gupy", "id": "renner"},
    {"nome": "WEG", "fonte": "gupy", "id": "weg"},
    # Bancos, seguros e previdência
    {"nome": "Banco Mercantil", "fonte": "gupy", "id": "mercantil"},
    {"nome": "Unicred", "fonte": "gupy", "id": "unicred"},
    {"nome": "Brasilprev", "fonte": "gupy", "id": "brasilprev"},
    {"nome": "Porto", "fonte": "gupy", "id": "porto"},
    {"nome": "Tokio Marine", "fonte": "gupy", "id": "tokiomarine"},
    {"nome": "Asaas", "fonte": "gupy", "id": "asaas"},
    # Saúde e varejo
    {"nome": "RD Saúde (Raia Drogasil)", "fonte": "gupy", "id": "rdsaude-corporativo"},
    {"nome": "Hapvida", "fonte": "gupy", "id": "hapvidandi"},
    {"nome": "C&A", "fonte": "gupy", "id": "cea"},
    {"nome": "Eurofarma", "fonte": "gupy", "id": "eurofarma"},
    {"nome": "Cristália", "fonte": "gupy", "id": "cristalia"},
    # Indústria, energia e telecom
    {"nome": "Suzano", "fonte": "gupy", "id": "suzano"},
    {"nome": "CSN", "fonte": "gupy", "id": "csn"},
    {"nome": "Usiminas", "fonte": "gupy", "id": "usiminas"},
    {"nome": "Tupy", "fonte": "gupy", "id": "tupy"},
    {"nome": "Ipiranga", "fonte": "gupy", "id": "ipiranga"},
    {"nome": "Mondelez", "fonte": "gupy", "id": "mondelez"},
    {"nome": "Algar", "fonte": "gupy", "id": "algar"},
    # Mobilidade e imóveis
    {"nome": "Movida", "fonte": "gupy", "id": "movida"},
    {"nome": "Unidas", "fonte": "gupy", "id": "unidas"},
    {"nome": "Kovi", "fonte": "gupy", "id": "kovi"},
    {"nome": "Cyrela", "fonte": "gupy", "id": "cyrela"},
    {"nome": "Tenda", "fonte": "gupy", "id": "tenda"},
    # Mídia e educação
    {"nome": "UOL", "fonte": "gupy", "id": "uol"},
    {"nome": "Estadão", "fonte": "gupy", "id": "estadao"},
    {"nome": "Afya", "fonte": "gupy", "id": "afya"},
    {"nome": "YDUQS", "fonte": "gupy", "id": "yduqs"},
    {"nome": "Cogna", "fonte": "gupy", "id": "cogna"},
    {"nome": "Arco Educação", "fonte": "greenhouse", "id": "arcoeducacao"},
]

# Cada perfil é uma busca diferente: um nível (estágio, júnior...) E uma
# área (TI, design...). A vaga precisa bater nos dois.
#   "pedacos": basta aparecer em qualquer lugar do título.
#   "palavras": só vale a palavra inteira ("intern" não pega "internal").
#   "tipos": alguns sistemas dizem o tipo da vaga, além do título.
perfis = [
    {
        "nome": "TI (estágio, trainee, júnior)",
        # Nome da variável de ambiente com o chat do Telegram que recebe o aviso.
        "chat": "TELEGRAM_CHAT_ID",
        # "estági" pega estágio; "estagi" pega estagiário(a) e estagio sem acento.
        "nivel_pedacos": ["estági", "estagi", "internship", "trainee", "júnior", "junior", "entry level"],
        "nivel_palavras": ["intern", "jr"],
        "nivel_tipos": ["vacancy_type_internship", "vacancy_type_trainee", "vacancy_type_junior", "intern"],
        # "programa de estágio/trainee" entra porque os programas grandes
        # costumam ter vaga de TI mesmo sem dizer no título.
        "area_pedacos": [
            "software", "desenvolvedor", "desenvolvimento de software",
            "desenvolvimento de sistemas", "developer", "dados", "analytics",
            "backend", "back-end", "frontend", "front-end", "fullstack", "full stack",
            "mobile", "android", "cloud", "devops", "infraestrutura", "sistemas",
            "segurança da informação", "cyber", "machine learning", "inteligência artificial",
            "tecnologia", "automation", "automação", "java", "python", "kotlin",
            "programa de estágio", "programa de trainee",
        ],
        "area_palavras": ["dev", "sre", "qa", "ios", "ia", "ai", "ti", "it", "bi", "ml", "tech", "data"],
    },
    {
        "nome": "Design (júnior, pleno)",
        # Se essa variável não existir, o aviso vai pro mesmo chat do perfil de TI.
        "chat": "TELEGRAM_CHAT_ID_DESIGN",
        "nivel_pedacos": ["júnior", "junior", "pleno", "mid-level", "mid level"],
        "nivel_palavras": ["jr", "pl"],
        "nivel_tipos": ["vacancy_type_junior"],
        "area_pedacos": [
            "design", "motion", "ilustra", "animação", "animacao", "animator",
            "gráfico", "grafico", "audiovisual", "vídeo", "video", "direção de arte",
            "diretor de arte", "art director", "criativ", "creative",
        ],
        "area_palavras": ["ui", "ux", "arte", "art", "3d"],
    },
]

# Se o local da vaga tiver algum destes, ela é no Brasil.
LUGARES_BRASIL = [
    "brasil", "brazil", "são paulo", "sao paulo", "rio de janeiro",
    "belo horizonte", "curitiba", "porto alegre", "recife", "florianópolis",
    "florianopolis", "campinas", "osasco", "barueri", "remoto",
]

# O token do bot é a senha dele: nunca vai escrito no código. Ele fica numa
# variável de ambiente (no GitHub, num "secret"). os.environ.get lê a
# variável e devolve None se ela não existir.
TOKEN_TELEGRAM = os.environ.get("TELEGRAM_TOKEN")

pasta = os.path.dirname(os.path.abspath(__file__))
# O banco SQLite é um arquivo só, na mesma pasta do vagas.py.
caminho_banco = os.path.join(pasta, "vagas.db")


# ---------- Uma função de busca por sistema ----------
# Cada uma devolve uma lista de vagas, todas no mesmo formato:
# {"id": ..., "titulo": ..., "local": ..., "link": ..., "tipo": ...}

def buscar_greenhouse(id_empresa):
    link = f"https://boards-api.greenhouse.io/v1/boards/{id_empresa}/jobs"
    dados = requests.get(link, timeout=30).json()
    vagas = []
    for vaga in dados["jobs"]:
        vagas.append({
            "id": vaga["id"],
            "titulo": vaga["title"],
            "local": vaga["location"]["name"],
            "link": vaga["absolute_url"],
            "tipo": "",
        })
    return vagas


def buscar_lever(id_empresa):
    link = f"https://api.lever.co/v0/postings/{id_empresa}?mode=json"
    dados = requests.get(link, timeout=30).json()  # aqui já vem uma lista
    vagas = []
    for vaga in dados:
        vagas.append({
            "id": vaga["id"],
            "titulo": vaga["text"],
            "local": vaga["categories"].get("location", ""),
            "link": vaga["hostedUrl"],
            "tipo": "",
        })
    return vagas


def buscar_ashby(id_empresa):
    link = f"https://api.ashbyhq.com/posting-api/job-board/{id_empresa}"
    dados = requests.get(link, timeout=30).json()
    vagas = []
    for vaga in dados["jobs"]:
        vagas.append({
            "id": vaga["id"],
            "titulo": vaga["title"],
            "local": vaga["location"],
            "link": vaga["jobUrl"],
            "tipo": vaga.get("employmentType", ""),
        })
    return vagas


def buscar_smartrecruiters(id_empresa):
    # country=br já pede só vagas do Brasil. O site entrega no máximo
    # 100 por vez, então o while vai pedindo a próxima página (offset)
    # até não vir mais nada.
    vagas = []
    offset = 0
    while True:
        link = f"https://api.smartrecruiters.com/v1/companies/{id_empresa}/postings?country=br&limit=100&offset={offset}"
        dados = requests.get(link, timeout=30).json()
        for vaga in dados["content"]:
            vagas.append({
                "id": vaga["id"],
                "titulo": vaga["name"],
                "local": vaga["location"]["fullLocation"],
                "link": f"https://jobs.smartrecruiters.com/{id_empresa}/{vaga['id']}",
                "tipo": "",
            })
        offset = offset + 100
        if offset >= dados["totalFound"]:
            break
    return vagas


def buscar_gupy(id_empresa):
    # A Gupy não tem um endereço só de JSON: as vagas vêm escondidas
    # dentro da página, num bloco <script id="__NEXT_DATA__">. O re
    # (expressões regulares) recorta esse bloco, e o json.loads lê.
    link = f"https://{id_empresa}.gupy.io/"
    pagina = requests.get(link, timeout=30, headers={"User-Agent": "Mozilla/5.0"}).text
    bloco = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', pagina, re.S)
    dados = json.loads(bloco.group(1))
    vagas = []
    for vaga in dados["props"]["pageProps"]["jobs"]:
        endereco = (vaga.get("workplace") or {}).get("address") or {}
        local = f"{endereco.get('city', '')}, {endereco.get('country', '')}"
        vagas.append({
            "id": vaga["id"],
            "titulo": vaga["title"],
            "local": local,
            "link": f"https://{id_empresa}.gupy.io/jobs/{vaga['id']}",
            "tipo": vaga.get("type", ""),
        })
    return vagas


def buscar_workday(id_empresa):
    # O Santander tem mais de mil vagas no mundo, mas o Workday deixa filtrar
    # por país: o código abaixo é o "Brazil" dele (umas 350 vagas). Aqui é
    # post (enviar), porque o pedido vai num pacote JSON. Ele entrega 20 por
    # vez, então o while pede a próxima página até acabar.
    link = "https://santander.wd3.myworkdayjobs.com/wday/cxs/santander/SantanderCareers/jobs"
    brasil = "1a29bb1357b240ab99a2fa755cc87c0e"
    cabecalho = {"Accept": "application/json", "User-Agent": "Mozilla/5.0"}
    vagas = []
    offset = 0
    total = 0
    while True:
        pedido = {"limit": 20, "offset": offset, "searchText": "",
                  "appliedFacets": {"locationCountry": [brasil]}}

        # Pedido demais de uma vez faz o site responder 429 ("calma aí").
        # Então: até 3 tentativas, esperando 15 segundos entre elas.
        for tentativa in range(3):
            resposta = requests.post(link, json=pedido, headers=cabecalho, timeout=30)
            if resposta.status_code != 429:
                break
            time.sleep(15)
        if resposta.status_code != 200:
            raise Exception(f"código {resposta.status_code}: {resposta.text[:150]}")
        dados = resposta.json()

        for vaga in dados["jobPostings"]:
            if "title" not in vaga:
                continue  # algumas vêm sem título, só com o código: pula
            vagas.append({
                "id": vaga["externalPath"],
                "titulo": vaga["title"],
                # O filtro de país já garante Brasil, mas o Workday às vezes
                # escreve só "2 Locations". O ", Brasil" faz passar no no_brasil.
                "local": f"{vaga.get('locationsText') or ''}, Brasil".strip(", "),
                "link": "https://santander.wd3.myworkdayjobs.com/pt-BR/SantanderCareers" + vaga["externalPath"],
                "tipo": "",
            })
        if offset == 0:
            total = dados["total"]  # o Workday só diz o total na 1ª página
        offset = offset + 20
        if offset >= total or offset >= 1000:
            break
        time.sleep(1)  # uma pausa de 1 segundo entre as páginas, pra não incomodar
    return vagas


# Dicionário que liga o nome da fonte à função que busca nela.
# Funções também podem ser guardadas numa caixinha!
buscadores = {
    "greenhouse": buscar_greenhouse,
    "lever": buscar_lever,
    "ashby": buscar_ashby,
    "smartrecruiters": buscar_smartrecruiters,
    "gupy": buscar_gupy,
    "workday": buscar_workday,
}


# ---------- Filtros ----------

def bate(titulo, pedacos, palavras):
    # True se algum pedaço aparece no título, ou se alguma palavra
    # aparece inteira.
    for pedaco in pedacos:
        if pedaco in titulo:
            return True
    for palavra in re.split(r"[^\w]+", titulo):  # quebra o título em palavras
        if palavra in palavras:
            return True
    return False


def serve_pro_perfil(vaga, perfil):
    titulo = vaga["titulo"].lower()
    nivel_ok = vaga["tipo"].lower() in perfil["nivel_tipos"] or bate(titulo, perfil["nivel_pedacos"], perfil["nivel_palavras"])
    area_ok = bate(titulo, perfil["area_pedacos"], perfil["area_palavras"])
    return nivel_ok and area_ok  # precisa bater o nível E a área


def no_brasil(vaga):
    local = (vaga["local"] or "").lower()
    if local.strip(" ,") == "":
        return False  # sem local: no Santander, isso é vaga de fora do Brasil
    for lugar in LUGARES_BRASIL:
        if lugar in local:
            return True
    return False


# ---------- Telegram ----------

def enviar_telegram(chat_id, texto):
    # post (enviar) pro endereço do bot. O Telegram responde com "ok": true
    # se a mensagem chegou.
    link = f"https://api.telegram.org/bot{TOKEN_TELEGRAM}/sendMessage"
    pacote = {"chat_id": chat_id, "text": texto, "disable_web_page_preview": True}
    resposta = requests.post(link, data=pacote, timeout=30).json()
    if not resposta["ok"]:
        raise Exception(resposta.get("description", "erro desconhecido"))


def dividir_mensagens(titulo, textos):
    # O Telegram aceita no máximo 4096 letras por mensagem. Vamos enchendo
    # uma mensagem até perto de 3500 e começamos outra.
    mensagens = []
    atual = titulo
    for texto in textos:
        if len(atual) + len(texto) > 3500:
            mensagens.append(atual)
            atual = ""
        atual = atual + "\n\n" + texto
    mensagens.append(atual.strip())
    return mensagens


# ---------- Banco de dados (SQLite) ----------
# O banco é o armário; a tabela "vagas" é uma gaveta; cada linha é a ficha
# de uma vaga já avisada.

def abrir_banco():
    banco = sqlite3.connect(caminho_banco)  # cria o arquivo se não existir
    # CREATE TABLE IF NOT EXISTS: cria a gaveta só na primeira vez.
    # PRIMARY KEY: a chave não pode repetir, o próprio banco garante.
    banco.execute("""
        CREATE TABLE IF NOT EXISTS vagas (
            chave    TEXT PRIMARY KEY,
            perfil   TEXT,
            empresa  TEXT,
            titulo   TEXT,
            local    TEXT,
            link     TEXT,
            vista_em TEXT
        )
    """)
    return banco


def ja_vista(banco, chave):
    # O "?" é um espaço reservado: o sqlite3 encaixa a chave ali com
    # segurança. Nunca monte SQL com f-string, porque um título com aspas
    # quebraria o comando (ou pior, viraria um comando novo).
    resultado = banco.execute("SELECT * FROM vagas WHERE chave = ?", (chave,))
    return resultado.fetchone() is not None  # None = voltou vazio = vaga nova


def marcar_vista(banco, vaga):
    banco.execute(
        "INSERT INTO vagas VALUES (?, ?, ?, ?, ?, ?, ?)",
        (vaga["chave"], vaga["perfil"], vaga["empresa"], vaga["titulo"],
         vaga["local"], vaga["link"], datetime.now().isoformat(timespec="seconds")),
    )


# ---------- Programa principal ----------

# 1. Abre o banco (no lugar de carregar o vagas_vistas.json)
banco = abrir_banco()

# Pra cada perfil, guardamos as vagas novas. Elas só entram no banco depois
# que o aviso sair, assim uma falha no Telegram não faz você perder a vaga.
novas = {}
for perfil in perfis:
    novas[perfil["nome"]] = []

# 2. Passa por cada empresa (busca uma vez só e testa nos dois perfis)
for empresa in empresas:
    # O GitHub Actions cria sozinho a variável GITHUB_ACTIONS. Se ela existe,
    # estamos lá, e as empresas marcadas "so_no_computador" são puladas.
    # O .get devolve False quando a ficha não tem essa chave.
    if empresa.get("so_no_computador") and os.environ.get("GITHUB_ACTIONS"):
        continue

    buscar = buscadores[empresa["fonte"]]

    # Se um site estiver fora do ar ou mudar o formato, o except mostra
    # o erro e o continue segue pra próxima empresa.
    try:
        vagas = buscar(empresa["id"])
    except Exception as erro:
        print("Erro ao buscar", empresa["nome"], "-", erro)
        continue

    # 3. Filtra e guarda só as novas
    for vaga in vagas:
        if not no_brasil(vaga):
            continue
        for perfil in perfis:
            # A chave leva o perfil e a fonte na frente: dois sistemas podem
            # usar o mesmo número, e uma vaga pode servir pros dois perfis.
            chave = f"{perfil['nome']}-{empresa['fonte']}-{vaga['id']}"
            chaves_desta_rodada = [n["chave"] for n in novas[perfil["nome"]]]
            if not serve_pro_perfil(vaga, perfil):
                continue
            if chave in chaves_desta_rodada or ja_vista(banco, chave):
                continue
            novas[perfil["nome"]].append({
                "chave": chave,
                "perfil": perfil["nome"],
                "empresa": empresa["nome"],
                "titulo": vaga["titulo"].strip(),
                "local": vaga["local"],
                "link": vaga["link"],
            })

# 4. Mostra na tela e avisa no Telegram, um perfil de cada vez
for perfil in perfis:
    lista = novas[perfil["nome"]]
    titulo = f"{perfil['nome']}: {len(lista)} vaga(s) nova(s)"
    print(f"\n===== {titulo} =====")
    textos = []
    for vaga in lista:
        textos.append(f"{vaga['empresa']} - {vaga['titulo']} ({vaga['local']})\n{vaga['link']}")
    for texto in textos:
        print(texto)

    if len(lista) == 0:
        continue

    chat_id = os.environ.get(perfil["chat"]) or os.environ.get("TELEGRAM_CHAT_ID")
    if TOKEN_TELEGRAM and chat_id:
        try:
            for mensagem in dividir_mensagens(titulo, textos):
                enviar_telegram(chat_id, mensagem)
            print("-> aviso enviado no Telegram")
        except Exception as erro:
            # Não grava no banco: na próxima rodada ele tenta de novo.
            print("-> erro ao enviar no Telegram:", erro)
            continue
    else:
        print("-> Telegram não configurado, só mostrei na tela")

    # 5. Deu certo (ou não tem Telegram): agora sim grava no banco.
    # O commit é o "salvar": sem ele, as linhas novas se perdem ao fechar.
    for vaga in lista:
        marcar_vista(banco, vaga)
    banco.commit()

banco.close()
