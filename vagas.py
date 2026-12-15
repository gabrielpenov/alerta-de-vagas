import json
import os
import re
import sqlite3
import time
from datetime import datetime
import anthropic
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
    # Internacionais que contratam remoto (servem pro perfil Internacional)
    {"nome": "Canonical (Ubuntu)", "fonte": "greenhouse", "id": "canonical"},
    {"nome": "GitLab", "fonte": "greenhouse", "id": "gitlab"},
    {"nome": "Grafana Labs", "fonte": "greenhouse", "id": "grafanalabs"},
    {"nome": "Elastic", "fonte": "greenhouse", "id": "elastic"},
    {"nome": "Cloudflare", "fonte": "greenhouse", "id": "cloudflare"},
    {"nome": "Datadog", "fonte": "greenhouse", "id": "datadog"},
    {"nome": "MongoDB", "fonte": "greenhouse", "id": "mongodb"},
    {"nome": "Twilio", "fonte": "greenhouse", "id": "twilio"},
    {"nome": "Okta", "fonte": "greenhouse", "id": "okta"},
    {"nome": "Mozilla", "fonte": "greenhouse", "id": "mozilla"},
    {"nome": "Wikimedia", "fonte": "greenhouse", "id": "wikimedia"},
    {"nome": "Netlify", "fonte": "greenhouse", "id": "netlify"},
    {"nome": "Typeform", "fonte": "greenhouse", "id": "typeform"},
    {"nome": "CircleCI", "fonte": "greenhouse", "id": "circleci"},
    {"nome": "JetBrains", "fonte": "greenhouse", "id": "jetbrains"},
    {"nome": "Celonis", "fonte": "greenhouse", "id": "celonis"},
    {"nome": "SumUp", "fonte": "greenhouse", "id": "sumup"},
    {"nome": "Wise", "fonte": "greenhouse", "id": "wise"},
    {"nome": "N26", "fonte": "greenhouse", "id": "n26"},
    {"nome": "Bitpanda", "fonte": "greenhouse", "id": "bitpanda"},
    {"nome": "Feedzai", "fonte": "greenhouse", "id": "feedzai"},
    {"nome": "Sword Health", "fonte": "greenhouse", "id": "swordhealth"},
    {"nome": "Wizeline", "fonte": "greenhouse", "id": "wizeline"},
    {"nome": "Toptal", "fonte": "lever", "id": "toptal"},
    {"nome": "PostHog", "fonte": "ashby", "id": "posthog"},
    {"nome": "Supabase", "fonte": "ashby", "id": "supabase"},
    {"nome": "n8n", "fonte": "ashby", "id": "n8n"},
    {"nome": "Sentry", "fonte": "ashby", "id": "sentry"},
    {"nome": "ClickHouse", "fonte": "ashby", "id": "clickhouse"},
    {"nome": "Linear", "fonte": "ashby", "id": "linear"},
    {"nome": "Zapier", "fonte": "ashby", "id": "zapier"},
    {"nome": "Synthesia", "fonte": "ashby", "id": "synthesia"},
    {"nome": "ElevenLabs", "fonte": "ashby", "id": "elevenlabs"},
    {"nome": "Metabase", "fonte": "lever", "id": "metabase"},
    {"nome": "ConsenSys", "fonte": "greenhouse", "id": "consensys"},
    {"nome": "Kong", "fonte": "ashby", "id": "kong"},
    {"nome": "Oyster", "fonte": "ashby", "id": "oyster"},
    {"nome": "ClickUp", "fonte": "ashby", "id": "clickup"},
    {"nome": "Cohere", "fonte": "ashby", "id": "cohere"},
    {"nome": "Railway", "fonte": "ashby", "id": "railway"},
    {"nome": "Sanity", "fonte": "ashby", "id": "sanity"},
    {"nome": "1Password", "fonte": "ashby", "id": "1password"},
    {"nome": "Ledger", "fonte": "ashby", "id": "ledger"},
    {"nome": "OpenAI", "fonte": "ashby", "id": "openai"},
    {"nome": "Alan", "fonte": "ashby", "id": "alan"},
    {"nome": "Pennylane", "fonte": "ashby", "id": "pennylane"},
    {"nome": "Qonto", "fonte": "ashby", "id": "qonto"},
    {"nome": "Swile", "fonte": "lever", "id": "swile"},
    {"nome": "Contentsquare", "fonte": "lever", "id": "contentsquare"},
    {"nome": "Coinbase", "fonte": "greenhouse", "id": "coinbase"},
    {"nome": "Dataiku", "fonte": "greenhouse", "id": "dataiku"},
    {"nome": "PlanetScale", "fonte": "greenhouse", "id": "planetscale"},
    {"nome": "Brave", "fonte": "greenhouse", "id": "brave"},
    {"nome": "Honeycomb", "fonte": "greenhouse", "id": "honeycomb"},
    {"nome": "Mirakl", "fonte": "greenhouse", "id": "mirakl"},
    {"nome": "Turing", "fonte": "greenhouse", "id": "turing"},
    # Himalayas: site só de vagas remotas, de várias empresas. Cada vaga vem
    # com o nome da empresa dela.
    {"nome": "Himalayas", "fonte": "himalayas", "id": "todas"},
]

# Cada perfil é uma busca diferente: um nível (estágio, júnior...) E uma
# área (TI, design...). A vaga precisa bater nos dois.
#   "pedacos": basta aparecer em qualquer lugar do título.
#   "palavras": só vale a palavra inteira ("intern" não pega "internal").
#   "tipos": alguns sistemas dizem o tipo da vaga, além do título.
# A área de TI vale pra dois perfis (Brasil e Internacional), então fica
# separada aqui e os dois usam a mesma lista.
AREA_TI_PEDACOS = [
    "software", "desenvolvedor", "desenvolvimento de software",
    "desenvolvimento de sistemas", "developer", "dados", "analytics",
    "backend", "back-end", "frontend", "front-end", "fullstack", "full stack",
    "mobile", "android", "cloud", "devops", "infraestrutura", "sistemas",
    "segurança da informação", "cyber", "machine learning", "inteligência artificial",
    "tecnologia", "automation", "automação", "java", "python", "kotlin",
    "programa de estágio", "programa de trainee",
]
AREA_TI_PALAVRAS = ["dev", "sre", "qa", "ios", "ia", "ai", "ti", "it", "bi", "ml", "tech", "data"]

perfis = [
    {
        "nome": "TI (estágio, trainee, júnior)",
        "lugar": "brasil",  # só vagas no Brasil
        # Nome da variável de ambiente com o chat do Telegram que recebe o aviso.
        "chat": "TELEGRAM_CHAT_ID",
        # Quem procura vaga, em poucas linhas: é isso que a IA usa pra dar a nota.
        # EDITE com o seu curso, o que você sabe fazer e o que você quer.
        "sobre": (
            "Estudante procurando estágio, trainee ou primeira vaga júnior em TI. "
            "Interesse principal: engenharia de software e dados. "
            "Sabe Python (APIs, JSON, SQLite, automação com GitHub Actions) "
            "e fez um projeto de alerta de vagas com aviso no Telegram. "
            "Mora em São Paulo; aceita presencial, híbrido ou remoto."
        ),
        # "estági" pega estágio; "estagi" pega estagiário(a) e estagio sem acento.
        "nivel_pedacos": ["estági", "estagi", "internship", "trainee", "júnior", "junior", "entry level"],
        "nivel_palavras": ["intern", "jr"],
        "nivel_tipos": ["vacancy_type_internship", "vacancy_type_trainee", "vacancy_type_junior", "intern"],
        # "programa de estágio/trainee" entra porque os programas grandes
        # costumam ter vaga de TI mesmo sem dizer no título.
        "area_pedacos": AREA_TI_PEDACOS,
        "area_palavras": AREA_TI_PALAVRAS,
    },
    {
        "nome": "Design (júnior, pleno)",
        "lugar": "brasil",
        # Se essa variável não existir, o aviso vai pro mesmo chat do perfil de TI.
        "chat": "TELEGRAM_CHAT_ID_DESIGN",
        "sobre": (
            "Pessoa designer procurando vaga júnior ou pleno em design, "
            "principalmente motion design, design gráfico e UX/UI."
        ),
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
    {
        "nome": "Internacional (remoto, TI júnior)",
        # Só vagas de fora do Brasil, remotas, que aceitam quem está na Europa,
        # na América Latina ou no mundo todo (veja remoto_internacional).
        "lugar": "internacional",
        "chat": "TELEGRAM_CHAT_ID_INTERNACIONAL",
        # Este arquivo é público no GitHub: não ponha dado pessoal aqui.
        "sobre": (
            "Procura estágio ou primeira vaga júnior em TI, 100% remota, numa "
            "empresa de fora do Brasil. Interesse em engenharia de software e dados. "
            "Sabe Python (APIs, JSON, SQLite, automação com GitHub Actions)."
        ),
        # Vagas em inglês usam outras palavras pra nível de entrada.
        "nivel_pedacos": ["junior", "júnior", "internship", "trainee", "entry level",
                          "entry-level", "graduate", "new grad", "estági", "estagi"],
        "nivel_palavras": ["intern", "jr", "associate"],
        "nivel_tipos": ["entry-level", "intern", "vacancy_type_internship", "vacancy_type_junior"],
        "area_pedacos": AREA_TI_PEDACOS + ["engineer", "linux"],
        "area_palavras": AREA_TI_PALAVRAS,
    },
    {
        "nome": "Design internacional (remoto, júnior/pleno)",
        "lugar": "internacional",
        "chat": "TELEGRAM_CHAT_ID_DESIGN",  # vai pra mesma pessoa do Design
        "sobre": (
            "Pessoa designer procurando vaga júnior ou pleno, 100% remota, numa "
            "empresa de fora do Brasil: motion design, design gráfico, produto e UX/UI."
        ),
        # Vaga de design em inglês quase nunca diz "mid-level" (pleno): costuma
        # ser só "Product Designer". Então aceita título sem nível...
        "sem_nivel_ok": True,
        # ...mas recusa os que dizem que é sênior ou liderança.
        "excluir_pedacos": ["senior", "sênior", "lead", "staff", "principal", "head of",
                            "director", "manager", "expert"],
        "excluir_palavras": ["sr", "vp"],
        "nivel_pedacos": ["junior", "júnior", "mid-level", "mid level", "intermediate", "pleno"],
        "nivel_palavras": ["jr", "mid"],
        "nivel_tipos": ["entry-level"],
        # "graphic design" e não só "graphic": "Graphics Engineer" é programação.
        "area_pedacos": ["design", "motion", "illustrat", "animat", "graphic design", "video",
                         "art director", "3d"],
        "area_palavras": ["ui", "ux"],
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


def buscar_himalayas(id_empresa):
    # O Himalayas lista vagas remotas de muitas empresas, das mais novas pras
    # mais antigas, 20 por página. Cada resposta traz um "nextCursor", que é o
    # marcador da próxima página. Como o script roda de hora em hora, as 10
    # primeiras páginas (200 vagas mais novas) bastam.
    vagas = []
    cursor = None
    for pagina in range(10):
        link = "https://himalayas.app/jobs/api?limit=20"
        if cursor:
            link = link + f"&cursor={cursor}"
        dados = requests.get(link, timeout=30, headers={"User-Agent": "alerta-de-vagas"}).json()
        for vaga in dados["jobs"]:
            # Lista vazia de países quer dizer: aceita gente do mundo todo.
            paises = vaga.get("locationRestrictions") or ["Worldwide"]
            nivel = " ".join(vaga.get("seniority") or []).lower()
            vagas.append({
                "id": vaga["guid"],
                "titulo": vaga["title"],
                # "(remote)" em inglês: "remoto" em português o filtro de Brasil
                # entenderia como vaga brasileira.
                "local": ", ".join(paises) + " (remote)",
                "link": vaga["guid"],
                "tipo": "entry-level" if "entry" in nivel else "",
                "empresa": f"{vaga['companyName']} (via Himalayas)",
            })
        cursor = dados.get("nextCursor")
        if not cursor:
            break
        time.sleep(0.5)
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
    "himalayas": buscar_himalayas,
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
    # Palavras que derrubam a vaga na hora (ex.: "senior" no perfil de design
    # internacional). O .get devolve lista vazia nos perfis que não têm isso.
    if bate(titulo, perfil.get("excluir_pedacos", []), perfil.get("excluir_palavras", [])):
        return False
    nivel_ok = (
        perfil.get("sem_nivel_ok", False)
        or vaga["tipo"].lower() in perfil["nivel_tipos"]
        or bate(titulo, perfil["nivel_pedacos"], perfil["nivel_palavras"])
    )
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


# Sinais de que a vaga é remota, e regiões que servem pro perfil Internacional.
REMOTO_PEDACOS = ["remote", "remoto", "home based", "home-based", "anywhere",
                  "worldwide", "work from home", "distributed"]
REGIOES_PEDACOS = [
    "europe", "european union", "portugal", "lisbon", "spain", "madrid", "barcelona",
    "germany", "berlin", "ireland", "dublin", "netherlands", "amsterdam", "france",
    "paris", "italy", "poland", "belgium", "austria", "sweden", "denmark", "finland",
    "czech", "romania", "greece", "estonia", "lithuania", "latvia", "luxembourg",
    "worldwide", "anywhere", "global", "latin america", "south america", "americas",
]
REGIOES_PALAVRAS = ["eu", "emea", "latam"]


def remoto_internacional(vaga):
    # Remota (no local ou no título) E numa região que serve E fora do Brasil
    # (as vagas do Brasil já caem no perfil de TI normal).
    local = (vaga["local"] or "").lower()
    remota = bate(local + " " + vaga["titulo"].lower(), REMOTO_PEDACOS, [])
    regiao = bate(local, REGIOES_PEDACOS, REGIOES_PALAVRAS)
    return remota and regiao and not no_brasil(vaga)


def lugar_ok(vaga, perfil):
    if perfil["lugar"] == "internacional":
        return remoto_internacional(vaga)
    return no_brasil(vaga)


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


# ---------- Nota de compatibilidade (IA) ----------
# O Claude lê o "sobre" do perfil e a lista de vagas novas e devolve uma
# nota de 0 a 10 pra cada uma. É uma chamada só por perfil, e só quando há
# vaga nova, então o custo fica baixo. Sem chave da Anthropic, o alerta
# funciona igual, só que sem nota.

MODELO_IA = "claude-opus-5-5"

# O formato da resposta: o Claude é obrigado a devolver um JSON assim.
FORMATO_NOTAS = {
    "type": "object",
    "properties": {
        "notas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "indice": {"type": "integer"},
                    "nota": {"type": "integer"},
                    "motivo": {"type": "string"},
                },
                "required": ["indice", "nota", "motivo"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["notas"],
    "additionalProperties": False,
}


def dar_notas(perfil, lista):
    # Sem chave (ou com a variável vazia, como fica no GitHub quando o secret
    # não existe), a nota fica desligada: nem chama a IA, então custo zero.
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("-> IA desligada (sem chave da Anthropic), vai sem nota")
        return

    # Monta a lista numerada: o número (índice) é como a gente sabe
    # de qual vaga é cada nota quando a resposta volta.
    linhas = ""
    for indice, vaga in enumerate(lista):
        linhas += f"{indice}. {vaga['titulo']} | {vaga['empresa']} | {vaga['local']}\n"

    pedido = (
        f"Quem procura vaga:\n{perfil['sobre']}\n\n"
        f"Vagas novas (número. título | empresa | local):\n{linhas}\n"
        "Dê uma nota de 0 a 10 para o quanto cada vaga combina com essa pessoa, "
        "olhando só o título, a empresa e o local (você não tem a descrição da vaga). "
        "10 = combina muito, 0 = não tem nada a ver. "
        "Para cada vaga, explique a nota em uma frase curta, em português."
    )

    try:
        cliente = anthropic.Anthropic()  # lê a chave da variável ANTHROPIC_API_KEY
        resposta = cliente.beta.messages.create(
            model=MODELO_IA,
            max_tokens=16000,
            # Se o modelo recusar o pedido por segurança, a própria API tenta
            # de novo com outro modelo ("fallback").
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            # effort "low": é uma tarefa simples, então pensa pouco e gasta menos.
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": FORMATO_NOTAS}},
            messages=[{"role": "user", "content": pedido}],
        )
    except anthropic.AuthenticationError:
        print("-> IA: chave da Anthropic inválida, vai sem nota")
        return
    except anthropic.RateLimitError:
        print("-> IA: limite de uso atingido, vai sem nota")
        return
    except anthropic.APIStatusError as erro:
        print(f"-> IA: erro {erro.status_code}, vai sem nota")
        return
    except anthropic.APIConnectionError:
        print("-> IA: sem conexão com a Anthropic, vai sem nota")
        return
    except Exception:
        # Sem chave nenhuma configurada, o SDK reclama aqui. É o normal
        # enquanto a nota estiver desligada: não chama nada e não custa nada.
        print("-> IA desligada (sem chave da Anthropic), vai sem nota")
        return

    if resposta.stop_reason != "end_turn":
        print("-> IA não respondeu direito (", resposta.stop_reason, "), vai sem nota")
        return

    # Com o "format", o primeiro bloco de texto é sempre um JSON válido.
    texto = next(bloco.text for bloco in resposta.content if bloco.type == "text")
    for item in json.loads(texto)["notas"]:
        indice = item["indice"]
        if 0 <= indice < len(lista):
            lista[indice]["nota"] = max(0, min(10, item["nota"]))  # garante 0 a 10
            lista[indice]["motivo"] = item["motivo"]


# ---------- Banco de dados (SQLite) ----------
# O banco é o armário; a tabela "vagas" é uma gaveta; cada linha é a ficha
# de uma vaga já avisada.

def abrir_banco(caminho=None):
    # "caminho" deixa os testes usarem um banco de mentira, sem mexer no real.
    banco = sqlite3.connect(caminho or caminho_banco)  # cria o arquivo se não existir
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
            vista_em TEXT,
            nota     INTEGER,
            motivo   TEXT
        )
    """)
    # Bancos criados antes da nota não têm essas duas colunas: o ALTER TABLE
    # acrescenta. Se a coluna já existir, o SQLite dá erro, e a gente ignora.
    for coluna in ["nota INTEGER", "motivo TEXT"]:
        try:
            banco.execute(f"ALTER TABLE vagas ADD COLUMN {coluna}")
        except sqlite3.OperationalError:
            pass
    return banco


def ja_vista(banco, chave):
    # O "?" é um espaço reservado: o sqlite3 encaixa a chave ali com
    # segurança. Nunca monte SQL com f-string, porque um título com aspas
    # quebraria o comando (ou pior, viraria um comando novo).
    resultado = banco.execute("SELECT * FROM vagas WHERE chave = ?", (chave,))
    return resultado.fetchone() is not None  # None = voltou vazio = vaga nova


def marcar_vista(banco, vaga):
    banco.execute(
        "INSERT INTO vagas (chave, perfil, empresa, titulo, local, link, vista_em, nota, motivo)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (vaga["chave"], vaga["perfil"], vaga["empresa"], vaga["titulo"],
         vaga["local"], vaga["link"], datetime.now().isoformat(timespec="seconds"),
         vaga["nota"], vaga["motivo"]),
    )


# ---------- Programa principal ----------
# Tudo dentro do main() só roda quando você executa o vagas.py. Quando outro
# arquivo faz "import vagas" (os testes, o resumo, a página), ele só pega
# as funções, sem sair buscando vagas.

def main():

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
            for perfil in perfis:
                if not lugar_ok(vaga, perfil):
                    continue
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
                    "empresa": vaga.get("empresa") or empresa["nome"],
                    "titulo": vaga["titulo"].strip(),
                    "local": vaga["local"],
                    "link": vaga["link"],
                    "nota": None,
                    "motivo": None,
                })

    # 4. Mostra na tela e avisa no Telegram, um perfil de cada vez
    for perfil in perfis:
        lista = novas[perfil["nome"]]
        titulo = f"{perfil['nome']}: {len(lista)} vaga(s) nova(s)"
        print(f"\n===== {titulo} =====")
        # A IA dá as notas, e as vagas que mais combinam vêm primeiro.
        # Vaga sem nota (IA desligada ou com erro) conta como -1 e vai pro fim.
        if len(lista) > 0:
            dar_notas(perfil, lista)
            lista.sort(key=lambda vaga: vaga["nota"] if vaga["nota"] is not None else -1, reverse=True)

        textos = []
        for vaga in lista:
            texto = f"{vaga['empresa']} - {vaga['titulo']} ({vaga['local']})\n{vaga['link']}"
            if vaga["nota"] is not None:
                texto = f"Nota {vaga['nota']}/10: {vaga['motivo']}\n" + texto
            textos.append(texto)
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


if __name__ == "__main__":
    main()
