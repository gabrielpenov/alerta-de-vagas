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


# ---------- Banco (SQLite) ----------

def nova_vaga_para_banco(chave):
    return {"chave": chave, "perfil": "TI", "empresa": "Teste", "titulo": "Estágio",
            "local": "São Paulo", "link": "https://exemplo.com", "nota": None, "motivo": None}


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
    cliente = types.SimpleNamespace(beta=types.SimpleNamespace(
        messages=types.SimpleNamespace(create=lambda **k: resposta)))
    monkeypatch.setattr(vagas.anthropic, "Anthropic", lambda *a, **k: cliente)

    lista = lista_para_nota()
    vagas.dar_notas(TI, lista)
    assert lista[0]["nota"] == 2
    assert lista[1]["nota"] == 10  # 15 vira 10
    assert lista[1]["motivo"] == "Software."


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
