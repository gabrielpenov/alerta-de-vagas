"""Testes do vagas.py. Rode com:  .venv/bin/python -m pytest

Cada função que começa com "test_" é um teste. O assert diz o que tem que
ser verdade; se não for, o pytest mostra qual teste falhou e por quê.
Nenhum teste acessa a internet nem gasta nada.
"""
import json
import os
import sys
import types

# Deixa o Python achar o vagas.py, que fica na pasta de cima.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import vagas  # noqa: E402

TI = vagas.perfis[0]
DESIGN = vagas.perfis[1]


def vaga(titulo, local="São Paulo, Brasil", tipo=""):
    # Uma vaga de mentira, no mesmo formato que as funções de busca devolvem.
    return {"titulo": titulo, "local": local, "tipo": tipo}


# ---------- Filtro de perfil ----------

def test_estagio_de_ti_passa():
    assert vagas.serve_pro_perfil(vaga("Estágio em Desenvolvimento de Software"), TI)
    assert vagas.serve_pro_perfil(vaga("Estagiário(a) de Dados"), TI)
    assert vagas.serve_pro_perfil(vaga("Software Engineer Intern"), TI)
    assert vagas.serve_pro_perfil(vaga("Analista de Sistemas Jr"), TI)


def test_estagio_sem_ser_ti_nao_passa():
    assert not vagas.serve_pro_perfil(vaga("Estágio Jurídico | Contencioso"), TI)
    assert not vagas.serve_pro_perfil(vaga("Analista de Desenvolvimento de Negócios Júnior"), TI)


def test_intern_so_vale_como_palavra_inteira():
    # "internal" e "international" não podem contar como estágio.
    assert not vagas.serve_pro_perfil(vaga("Internal Audit Manager - Data"), TI)
    assert not vagas.serve_pro_perfil(vaga("International Data Analyst"), TI)


def test_senior_de_ti_nao_passa():
    assert not vagas.serve_pro_perfil(vaga("Engenheiro de Software Sênior"), TI)


def test_tipo_da_vaga_conta_como_nivel():
    # A Gupy diz o tipo "internship" mesmo quando o título não diz "estágio".
    assert vagas.serve_pro_perfil(vaga("Analista de Dados", tipo="vacancy_type_internship"), TI)


def test_design_junior_e_pleno_passam():
    assert vagas.serve_pro_perfil(vaga("Designer Júnior | Pós-Produção"), DESIGN)
    assert vagas.serve_pro_perfil(vaga("Product Designer Pleno"), DESIGN)
    assert vagas.serve_pro_perfil(vaga("Motion Designer Jr"), DESIGN)


def test_luxemburgo_nao_e_ux():
    # Um bug antigo: "Luxemburgo" tem "ux" no meio e caía em Design.
    titulo = "Engenheiro de Software Sênior (PL/SQL) | IT Offshore BTG Europe (Luxemburgo)"
    assert not vagas.serve_pro_perfil(vaga(titulo), DESIGN)


# ---------- Filtro de Brasil ----------

def test_no_brasil():
    assert vagas.no_brasil(vaga("x", local="São Paulo, SP"))
    assert vagas.no_brasil(vaga("x", local="Belo Horizonte, MG"))
    assert vagas.no_brasil(vaga("x", local="2 Locations, Brasil"))
    assert not vagas.no_brasil(vaga("x", local="Madrid"))
    assert not vagas.no_brasil(vaga("x", local="London, UK"))
    assert not vagas.no_brasil(vaga("x", local=""))


# ---------- Telegram ----------

def test_dividir_mensagens_respeita_limite_e_nao_perde_vaga():
    textos = [f"Empresa {i} - Vaga número {i} (São Paulo)\nhttps://exemplo.com/{i}" for i in range(80)]
    mensagens = vagas.dividir_mensagens("TI: 80 vaga(s) nova(s)", textos)
    assert len(mensagens) > 1
    for mensagem in mensagens:
        assert len(mensagem) <= 4096  # limite do Telegram
    assert sum(m.count("https://") for m in mensagens) == 80


def vaga_pronta(empresa, titulo, origem=None, nota=None):
    return {"chave": f"TI-{empresa}-{titulo}", "perfil": "TI", "empresa": empresa,
            "origem": origem or empresa, "titulo": titulo, "local": "São Paulo",
            "link": f"https://exemplo.com/{titulo}", "nota": nota, "motivo": "combina" if nota else None}


def test_uma_mensagem_por_empresa_com_resumo_antes():
    perfil = {"nome": "TI", "icone": "💻"}
    lista = [vaga_pronta("Itaú", f"Estágio {i}") for i in range(5)]
    lista += [vaga_pronta("Nubank", "Dev Júnior")]
    lista += [vaga_pronta("Acme (via Himalayas)", "Junior Dev", origem="Himalayas"),
              vaga_pronta("Beta (via Himalayas)", "Junior QA", origem="Himalayas")]
    blocos = vagas.montar_mensagens(perfil, lista)
    resumo, itau, himalayas, nubank = blocos   # mais vagas vem primeiro
    assert "8 vaga(s) nova(s) em 3 empresa(s)" in resumo[0][0] and resumo[1] == []
    assert itau[0][0].startswith("💻 Itaú: 5 vaga(s)") and len(itau[1]) == 5
    assert "Acme: Junior Dev" in himalayas[0][0] and "via Himalayas" not in himalayas[0][0]
    assert "Itaú" not in nubank[0][0]


def test_com_nota_a_empresa_da_melhor_vaga_vem_primeiro():
    lista = [vaga_pronta("Itaú", "A", nota=3), vaga_pronta("Itaú", "B", nota=4),
             vaga_pronta("Nubank", "C", nota=9)]
    grupos = vagas.agrupar_por_empresa(lista)
    assert [nome for nome, _ in grupos] == ["Nubank", "Itaú"]


def test_telegram_grava_so_as_empresas_que_chegaram(monkeypatch, tmp_path):
    enviadas = []

    def telegram_falso(chat_id, texto):
        if "Zeta" in texto:
            raise Exception("caiu a internet")
        enviadas.append(texto)

    monkeypatch.setattr(vagas, "enviar_telegram", telegram_falso)
    monkeypatch.setattr(vagas, "PAUSA_TELEGRAM", 0)
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123")
    monkeypatch.setattr(vagas, "caminho_banco", str(tmp_path / "teste.db"))
    monkeypatch.setattr(vagas, "perfis", [p for p in vagas.perfis if p["nome"].startswith("TI")])
    monkeypatch.setattr(vagas, "empresas", [{"nome": "Alfa", "fonte": "falsa", "id": "a"},
                                            {"nome": "Zeta", "fonte": "falsa", "id": "z"}])
    monkeypatch.setattr(vagas, "buscadores", {"falsa": lambda i: [
        {"id": i, "titulo": "Estágio em Desenvolvimento de Software", "local": "São Paulo", "link": "https://x", "tipo": ""}]})
    monkeypatch.setattr(vagas, "TOKEN_TELEGRAM", "falso")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    vagas.main()
    assert len(enviadas) == 2   # resumo + Alfa; Zeta falhou
    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    assert [e for (e,) in banco.execute("SELECT empresa FROM vagas")] == ["Alfa"]


# ---------- Banco (SQLite) ----------

def nova_vaga_para_banco(chave):
    return {"chave": chave, "perfil": "TI", "empresa": "Teste", "titulo": "Estágio",
            "local": "São Paulo", "link": "https://exemplo.com", "nota": None, "motivo": None,
            "origem": "Teste"}


def test_banco_lembra_das_vagas(tmp_path):
    # tmp_path é uma pasta temporária que o pytest cria e apaga depois.
    caminho = str(tmp_path / "teste.db")
    banco = vagas.abrir_banco(caminho)
    assert not vagas.ja_vista(banco, "TI-greenhouse-1")
    vagas.marcar_vista(banco, nova_vaga_para_banco("TI-greenhouse-1"))
    banco.commit()
    banco.close()

    # Abrindo de novo (como na próxima rodada), a vaga continua lá.
    banco = vagas.abrir_banco(caminho)
    assert vagas.ja_vista(banco, "TI-greenhouse-1")
    assert not vagas.ja_vista(banco, "TI-greenhouse-2")
    banco.close()


# ---------- Busca (com a internet "de mentira") ----------

def test_buscar_greenhouse_padroniza_o_formato(monkeypatch):
    # monkeypatch troca o requests.get por uma função nossa, então o teste
    # não acessa a internet e sempre recebe a mesma resposta.
    resposta_falsa = {"jobs": [{"id": 42, "title": "Estágio em TI",
                                "location": {"name": "São Paulo"},
                                "absolute_url": "https://exemplo.com/42"}]}
    falso = types.SimpleNamespace(json=lambda: resposta_falsa)
    monkeypatch.setattr(vagas.requests, "get", lambda *a, **k: falso)

    resultado = vagas.buscar_greenhouse("empresa")
    assert resultado == [{"id": 42, "titulo": "Estágio em TI", "local": "São Paulo",
                          "link": "https://exemplo.com/42", "tipo": ""}]


# ---------- Nota com IA (sem gastar nada) ----------

def lista_para_nota():
    return [
        {"titulo": "Analista Financeiro Jr", "empresa": "A", "local": "SP", "nota": None, "motivo": None},
        {"titulo": "Engenheiro de Software Jr", "empresa": "B", "local": "SP", "nota": None, "motivo": None},
    ]


def test_sem_chave_a_ia_nao_e_chamada(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    chamadas = []
    monkeypatch.setattr(vagas.anthropic, "Anthropic", lambda *a, **k: chamadas.append(1))
    lista = lista_para_nota()
    vagas.dar_notas(TI, lista)
    assert chamadas == []
    assert all(v["nota"] is None for v in lista)


def test_notas_da_ia_sao_lidas_e_limitadas_de_0_a_10(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-de-mentira")
    texto = json.dumps({"notas": [{"indice": 0, "nota": 2, "motivo": "Finanças."},
                                  {"indice": 1, "nota": 15, "motivo": "Software."}]})
    resposta = types.SimpleNamespace(stop_reason="end_turn",
                                     content=[types.SimpleNamespace(type="text", text=texto)])
    cliente = types.SimpleNamespace(messages=types.SimpleNamespace(create=lambda **k: resposta))
    monkeypatch.setattr(vagas.anthropic, "Anthropic", lambda *a, **k: cliente)

    lista = lista_para_nota()
    vagas.dar_notas(TI, lista)
    assert lista[0]["nota"] == 2
    assert lista[1]["nota"] == 10  # 15 vira 10
    assert lista[1]["motivo"] == "Software."


def test_curriculo_so_entra_no_perfil_que_usa(monkeypatch):
    monkeypatch.setenv("CURRICULO", "Sabe FastAPI")
    lista = [dict(lista_para_nota()[1], descricao="<p>Pede&nbsp;<b>Python</b></p>")]
    com = vagas.montar_pedido({"sobre": "Estudante", "usa_curriculo": True}, lista)
    sem = vagas.montar_pedido({"sobre": "Designer"}, lista)
    assert "Sabe FastAPI" in com and "Pede Python" in com
    assert "Sabe FastAPI" not in sem


def test_curriculo_vem_do_arquivo_ou_fica_vazio(monkeypatch, tmp_path):
    monkeypatch.setenv("CURRICULO", "")  # é assim que o GitHub manda secret que não existe
    monkeypatch.setattr(vagas, "pasta", str(tmp_path))
    assert vagas.ler_curriculo() == ""
    (tmp_path / "curriculo.txt").write_text("Do arquivo", encoding="utf-8")
    assert vagas.ler_curriculo() == "Do arquivo"


def test_descricao_do_greenhouse_e_limpa_e_erro_nao_derruba(monkeypatch):
    vaga_gh = {"titulo": "Dev", "fonte": "greenhouse", "id_empresa": "x", "id_vaga": 1, "descricao": ""}
    resposta = types.SimpleNamespace(json=lambda: {"content": "&lt;p&gt;Vaga&amp;nbsp;boa&lt;/p&gt;"})
    monkeypatch.setattr(vagas.requests, "get", lambda *a, **k: resposta)
    assert vagas.pegar_descricao(vaga_gh) == "Vaga boa"

    def caiu(*a, **k):
        raise Exception("fora do ar")

    monkeypatch.setattr(vagas.requests, "get", caiu)
    assert vagas.pegar_descricao(vaga_gh) == ""


def test_muitas_vagas_vao_em_lotes(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-de-mentira")
    tamanhos = []
    monkeypatch.setattr(vagas, "dar_notas_lote", lambda perfil, lote: tamanhos.append(len(lote)))
    vagas.dar_notas(TI, lista_para_nota() * 23)
    assert tamanhos == [20, 20, 6]


def test_explicacao_da_nota_so_vai_pro_telegram(monkeypatch, tmp_path, capsys):
    import pagina
    enviadas = []

    def notas_falsas(perfil, lista):
        for v in lista:
            v["nota"], v["motivo"] = 8, "SEGREDO do currículo"

    monkeypatch.setattr(vagas, "dar_notas", notas_falsas)
    monkeypatch.setattr(vagas, "enviar_telegram", lambda chat, texto: enviadas.append(texto))
    monkeypatch.setattr(vagas, "PAUSA_TELEGRAM", 0)
    monkeypatch.setattr(vagas, "TOKEN_TELEGRAM", "falso")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "123")
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setattr(vagas, "caminho_banco", str(tmp_path / "teste.db"))
    monkeypatch.setattr(vagas, "perfis", [p for p in vagas.perfis if p["nome"].startswith("TI")])
    monkeypatch.setattr(vagas, "empresas", [{"nome": "Alfa", "fonte": "falsa", "id": "a"}])
    monkeypatch.setattr(vagas, "buscadores", {"falsa": lambda i: [
        {"id": 1, "titulo": "Estágio em Software", "local": "São Paulo", "link": "https://x", "tipo": ""}]})
    vagas.main()

    assert any("SEGREDO" in texto for texto in enviadas)      # Telegram: tem
    tela = capsys.readouterr().out
    assert "Nota 8/10" in tela and "SEGREDO" not in tela       # logs: só a nota
    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    assert banco.execute("SELECT nota, motivo FROM vagas").fetchall() == [(8, None)]
    site = pagina.montar_pagina(banco)
    assert "8/10" in site and "SEGREDO" not in site            # site: só a nota


# ---------- Resumo semanal ----------

def test_resumo_conta_so_a_ultima_semana(tmp_path):
    from datetime import datetime
    import resumo

    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    linhas = [
        ("TI-a", "TI", "UOL", "2026-12-14T10:00:00"),
        ("TI-b", "TI", "UOL", "2026-12-13T10:00:00"),
        ("TI-c", "TI", "Itaú", "2026-12-12T10:00:00"),
        ("TI-velha", "TI", "BTG", "2026-11-01T10:00:00"),  # mais de 7 dias: fora
    ]
    for chave, perfil, empresa, data in linhas:
        banco.execute("INSERT INTO vagas (chave, perfil, empresa, titulo, vista_em)"
                      " VALUES (?, ?, ?, 'x', ?)", (chave, perfil, empresa, data))

    texto = resumo.montar_resumo(banco, agora=datetime(2026, 12, 15, 12, 0))
    assert "3 vaga(s) nova(s)" in texto
    assert "- UOL: 2" in texto
    assert "BTG" not in texto
    assert "Total no banco desde o começo: 4" in texto


# ---------- Página ----------

def test_pagina_escapa_html_e_links_perigosos(tmp_path):
    import pagina

    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    banco.execute("INSERT INTO vagas (chave, perfil, empresa, titulo, local, link, vista_em)"
                  " VALUES ('k', 'TI (estágio)', 'Empresa', '<script>alert(1)</script>', 'SP',"
                  " 'javascript:alert(1)', '2026-12-15T10:00:00')")
    html_gerado = pagina.montar_pagina(banco)
    assert "<script>alert(1)</script>" not in html_gerado
    assert "&lt;script&gt;" in html_gerado
    assert "javascript:alert" not in html_gerado


# ---------- Perfil Internacional (remoto) ----------

INTER = vagas.perfis[2]


def test_internacional_aceita_remoto_na_europa_ou_mundo():
    assert vagas.lugar_ok(vaga("x", local="Home based - Worldwide"), INTER)
    assert vagas.lugar_ok(vaga("x", local="Remote (EMEA)"), INTER)
    assert vagas.lugar_ok(vaga("x", local="Remote - EU"), INTER)
    assert vagas.lugar_ok(vaga("x", local="Portugal (remote)"), INTER)
    assert vagas.lugar_ok(vaga("x", local="LATAM - Remote"), INTER)


def test_internacional_recusa_presencial_e_fora_da_regiao():
    assert not vagas.lugar_ok(vaga("x", local="Berlin, Germany"), INTER)        # presencial
    assert not vagas.lugar_ok(vaga("x", local="Remote, United States"), INTER)  # só EUA
    assert not vagas.lugar_ok(vaga("x", local="US Remote"), INTER)


def test_vaga_remota_do_brasil_fica_no_perfil_de_ti_e_nao_repete():
    v = vaga("x", local="Brazil (remote)")
    assert vagas.lugar_ok(v, TI)
    assert not vagas.lugar_ok(v, INTER)


def test_internacional_entende_titulos_em_ingles():
    assert vagas.serve_pro_perfil(vaga("Graduate Software Engineer, Open Source and Linux"), INTER)
    assert vagas.serve_pro_perfil(vaga("Associate Linux Support Engineer"), INTER)
    assert vagas.serve_pro_perfil(vaga("Data Engineering Intern"), INTER)
    assert not vagas.serve_pro_perfil(vaga("Senior Software Engineer"), INTER)
    assert not vagas.serve_pro_perfil(vaga("Graduate Recruitment Analyst"), INTER)


def test_buscar_himalayas(monkeypatch):
    pagina = {"jobs": [{"guid": "https://himalayas.app/x", "title": "Junior Developer",
                        "locationRestrictions": [], "seniority": ["Entry-level"],
                        "companyName": "Acme"}], "nextCursor": None}
    monkeypatch.setattr(vagas.requests, "get", lambda *a, **k: types.SimpleNamespace(json=lambda: pagina))
    resultado = vagas.buscar_himalayas("todas")
    assert resultado[0]["local"] == "Worldwide (remote)"
    assert resultado[0]["tipo"] == "entry-level"
    assert resultado[0]["empresa"] == "Acme (via Himalayas)"


def test_vaga_remota_de_portugal_nao_conta_como_brasil():
    # Bug pego pelo teste acima: "remoto" fazia vaga de Portugal virar brasileira.
    assert not vagas.no_brasil(vaga("x", local="Portugal (remote)"))


# ---------- Perfil Design internacional ----------

DESIGN_INTER = vagas.perfis[3]


def test_design_internacional_aceita_sem_nivel_e_recusa_senior():
    assert vagas.serve_pro_perfil(vaga("Product Designer"), DESIGN_INTER)
    assert vagas.serve_pro_perfil(vaga("Motion Designer"), DESIGN_INTER)
    assert vagas.serve_pro_perfil(vaga("Junior Graphic Designer"), DESIGN_INTER)
    assert vagas.serve_pro_perfil(vaga("UI/UX Designer (Mid-level)"), DESIGN_INTER)
    assert not vagas.serve_pro_perfil(vaga("Senior Product Designer"), DESIGN_INTER)
    assert not vagas.serve_pro_perfil(vaga("Lead Brand Designer"), DESIGN_INTER)
    assert not vagas.serve_pro_perfil(vaga("Design Manager"), DESIGN_INTER)
    assert not vagas.serve_pro_perfil(vaga("Software Engineer"), DESIGN_INTER)
    assert not vagas.serve_pro_perfil(vaga("C++/Rust Graphics and Windowing System Software Engineer"), DESIGN_INTER)


def test_design_internacional_so_remoto_fora_do_brasil():
    assert vagas.lugar_ok(vaga("x", local="Global Remote remote"), DESIGN_INTER)
    assert not vagas.lugar_ok(vaga("x", local="New York"), DESIGN_INTER)
    assert not vagas.lugar_ok(vaga("x", local="Brazil (remote)"), DESIGN_INTER)


def test_perfis_antigos_continuam_iguais_sem_nivel():
    # O "sem_nivel_ok" é só do design internacional: no Brasil, título sem
    # nível continua de fora.
    assert not vagas.serve_pro_perfil(vaga("Product Designer"), DESIGN)
    assert not vagas.serve_pro_perfil(vaga("Engenheiro de Software"), TI)


# ---------- Configuração em JSON ----------

def test_arquivos_json_carregam_certo():
    assert len(vagas.empresas) > 100
    assert vagas.empresas[-1]["fonte"] == "himalayas"  # tem que ser o último
    for empresa in vagas.empresas:
        assert empresa["fonte"] in vagas.buscadores, empresa
    for perfil in vagas.perfis:
        assert perfil["area_pedacos"] and perfil["lugar"] in ("brasil", "internacional")


# ---------- Fonte quebrada e vaga repetida ----------

def test_conta_falhas_seguidas_e_zera_quando_volta(tmp_path):
    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    assert vagas.registrar_falha(banco, "Acme", "erro 1") == 1
    assert vagas.registrar_falha(banco, "Acme", "erro 2") == 2
    assert vagas.registrar_falha(banco, "Acme", "erro 3") == 3
    assert vagas.registrar_sucesso(banco, "Acme") == 3   # tinha 3 falhas
    assert vagas.registrar_sucesso(banco, "Acme") == 0   # já zerou
    assert vagas.registrar_falha(banco, "Acme", "de novo") == 1


def test_normalizar_junta_nomes_parecidos():
    assert vagas.normalizar("Canonical (Ubuntu)") == vagas.normalizar("Canonical")
    assert vagas.normalizar("Junior Developer!") == vagas.normalizar("junior developer")
    assert vagas.normalizar("Acme") != vagas.normalizar("Acme Labs")


def rodar_main(monkeypatch, tmp_path, empresas, buscadores):
    # Roda o main() inteiro com sites de mentira e um banco temporário.
    monkeypatch.setattr(vagas, "caminho_banco", str(tmp_path / "teste.db"))
    monkeypatch.setattr(vagas, "empresas", empresas)
    monkeypatch.setattr(vagas, "buscadores", buscadores)
    monkeypatch.setattr(vagas, "TOKEN_TELEGRAM", None)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    vagas.main()
    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    return banco


def test_vaga_do_himalayas_que_ja_veio_da_empresa_nao_repete(monkeypatch, tmp_path):
    direto = [{"id": 1, "titulo": "Junior Software Engineer", "local": "Home based - Worldwide",
               "link": "https://a", "tipo": ""}]
    himalayas = [{"id": "h1", "titulo": "Junior Software Engineer", "local": "Worldwide (remote)",
                  "link": "https://h", "tipo": "", "empresa": "Acme (via Himalayas)", "empresa_base": "Acme"},
                 {"id": "h2", "titulo": "Junior Data Engineer", "local": "Worldwide (remote)",
                  "link": "https://h2", "tipo": "", "empresa": "Outra (via Himalayas)", "empresa_base": "Outra"}]
    banco = rodar_main(monkeypatch, tmp_path,
                       [{"nome": "Acme (Labs)", "fonte": "falsa", "id": "x"},
                        {"nome": "Himalayas", "fonte": "himalayas_falso", "id": "todas"}],
                       {"falsa": lambda i: direto, "himalayas_falso": lambda i: himalayas})
    titulos = sorted(t for (t,) in banco.execute("SELECT titulo FROM vagas"))
    assert titulos == ["Junior Data Engineer", "Junior Software Engineer"]  # sem repetir


def test_avisa_uma_vez_quando_a_fonte_quebra(monkeypatch, tmp_path):
    avisos = []
    monkeypatch.setattr(vagas, "avisar", avisos.append)

    def quebrada(i):
        raise ValueError("site mudou")

    for rodada in range(5):
        rodar_main(monkeypatch, tmp_path, [{"nome": "Acme", "fonte": "falsa", "id": "x"}],
                   {"falsa": quebrada})
    assert len(avisos) == 1 and "Acme deu erro 3 rodadas seguidas" in avisos[0]

    # Quando volta a funcionar, avisa que voltou.
    rodar_main(monkeypatch, tmp_path, [{"nome": "Acme", "fonte": "falsa", "id": "x"}],
               {"falsa": lambda i: []})
    assert avisos[-1] == "Acme voltou a funcionar."


# ---------- Vagas fechadas ----------

def banco_com_duas_vagas(tmp_path):
    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    for numero in (1, 2):
        v = nova_vaga_para_banco(f"TI-greenhouse-{numero}")
        v["origem"] = "Acme"
        vagas.marcar_vista(banco, v)
    return banco


def situacao(banco):
    return dict(banco.execute("SELECT chave, fechada_em IS NOT NULL FROM vagas"))


ACME = {"nome": "Acme", "fonte": "greenhouse", "id": "acme"}


def test_vaga_que_sumiu_fica_fechada_e_a_outra_continua_aberta(tmp_path):
    banco = banco_com_duas_vagas(tmp_path)
    assert vagas.marcar_fechadas(banco, ACME, [{"id": 1}]) == 1
    assert situacao(banco) == {"TI-greenhouse-1": 0, "TI-greenhouse-2": 1}
    # Não é apagada: o banco continua lembrando dela.
    assert vagas.ja_vista(banco, "TI-greenhouse-2")


def test_vaga_que_volta_reabre(tmp_path):
    banco = banco_com_duas_vagas(tmp_path)
    vagas.marcar_fechadas(banco, ACME, [{"id": 1}])
    vagas.marcar_fechadas(banco, ACME, [{"id": 1}, {"id": 2}])
    assert situacao(banco) == {"TI-greenhouse-1": 0, "TI-greenhouse-2": 0}


def test_lista_vazia_e_himalayas_nao_fecham_nada(tmp_path):
    banco = banco_com_duas_vagas(tmp_path)
    assert vagas.marcar_fechadas(banco, ACME, []) == 0
    assert vagas.marcar_fechadas(banco, {"nome": "Acme", "fonte": "himalayas", "id": "x"}, [{"id": 9}]) == 0
    assert situacao(banco) == {"TI-greenhouse-1": 0, "TI-greenhouse-2": 0}


def test_vaga_de_outra_empresa_nao_e_afetada(tmp_path):
    banco = banco_com_duas_vagas(tmp_path)
    outra = {"nome": "Outra", "fonte": "greenhouse", "id": "outra"}
    assert vagas.marcar_fechadas(banco, outra, [{"id": 99}]) == 0


def test_vagas_antigas_ganham_origem(tmp_path):
    caminho = str(tmp_path / "teste.db")
    banco = vagas.abrir_banco(caminho)
    banco.execute("INSERT INTO vagas (chave, perfil, empresa, titulo) VALUES"
                  " ('a', 'TI', 'Itaú', 'x'), ('b', 'TI', 'Acme (via Himalayas)', 'y')")
    banco.commit()
    banco.close()
    banco = vagas.abrir_banco(caminho)  # ao abrir, preenche a origem
    assert dict(banco.execute("SELECT chave, origem FROM vagas")) == {"a": "Itaú", "b": "Himalayas"}


def test_pagina_mostra_so_as_abertas(tmp_path):
    import pagina
    banco = banco_com_duas_vagas(tmp_path)
    banco.execute("UPDATE vagas SET titulo = 'Vaga aberta' WHERE chave = 'TI-greenhouse-1'")
    banco.execute("UPDATE vagas SET titulo = 'Vaga fechada', fechada_em = '2026-12-15T10:00:00'"
                  " WHERE chave = 'TI-greenhouse-2'")
    html_gerado = pagina.montar_pagina(banco)
    assert "Vaga aberta" in html_gerado
    assert "Vaga fechada" not in html_gerado
    assert "1 já fecharam" in html_gerado


def test_resumo_conta_as_que_fecharam(tmp_path):
    from datetime import datetime
    import resumo
    banco = vagas.abrir_banco(str(tmp_path / "teste.db"))
    banco.execute("INSERT INTO vagas (chave, perfil, empresa, titulo, vista_em, fechada_em) VALUES"
                  " ('a', 'TI', 'X', 't', '2026-12-04T10:00:00', '2026-12-14T10:00:00')")
    texto = resumo.montar_resumo(banco, agora=datetime(2026, 12, 15, 12, 0))
    assert "1 vaga(s) fecharam na semana, depois de ficar abertas 10 dia(s) em média." in texto


def test_pedido_pra_ia_usa_haiku_sem_fallback(monkeypatch):
    # O Haiku 5.5 não aceita "fallbacks": se alguém voltar com isso, o teste avisa.
    monkeypatch.setenv("ANTHROPIC_API_KEY", "chave-de-mentira")
    pedidos = []
    texto = json.dumps({"notas": [{"indice": 0, "nota": 5, "motivo": "ok"}]})
    resposta = types.SimpleNamespace(stop_reason="end_turn",
                                     content=[types.SimpleNamespace(type="text", text=texto)])

    def create(**pedido):
        pedidos.append(pedido)
        return resposta

    cliente = types.SimpleNamespace(messages=types.SimpleNamespace(create=create))
    monkeypatch.setattr(vagas.anthropic, "Anthropic", lambda *a, **k: cliente)
    vagas.dar_notas(TI, lista_para_nota()[:1])

    pedido = pedidos[0]
    assert pedido["model"] == "claude-haiku-5-5"
    assert "fallbacks" not in pedido and "betas" not in pedido
    assert pedido["output_config"]["effort"] == "low"
    assert pedido["output_config"]["format"]["type"] == "json_schema"
