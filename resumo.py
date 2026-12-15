"""Resumo semanal: lê o vagas.db e manda no Telegram quantas vagas apareceram
nos últimos 7 dias e quais empresas mais abriram vaga.

Roda sozinho todo domingo pelo GitHub (.github/workflows/resumo.yml), ou na
mão:  .venv/bin/python resumo.py
"""
import os
from datetime import datetime, timedelta

# Reaproveita o que já existe no vagas.py: o banco e o envio pro Telegram.
from vagas import TOKEN_TELEGRAM, abrir_banco, enviar_telegram


def montar_resumo(banco, agora=None):
    agora = agora or datetime.now()
    # As datas estão salvas como texto "2026-12-15T17:31:00". Nesse formato,
    # comparar texto com >= funciona igual a comparar datas.
    desde = (agora - timedelta(days=7)).isoformat(timespec="seconds")

    # Só as linhas com empresa: as 39 primeiras vagas (de antes do banco)
    # foram migradas só com a chave.
    por_perfil = banco.execute(
        "SELECT perfil, COUNT(*) FROM vagas"
        " WHERE vista_em >= ? AND empresa IS NOT NULL"
        " GROUP BY perfil ORDER BY perfil",
        (desde,),
    ).fetchall()

    top_empresas = banco.execute(
        "SELECT empresa, COUNT(*) FROM vagas"
        " WHERE vista_em >= ? AND empresa IS NOT NULL"
        " GROUP BY empresa ORDER BY COUNT(*) DESC, empresa LIMIT 5",
        (desde,),
    ).fetchall()

    melhores = banco.execute(
        "SELECT empresa, titulo, nota, link FROM vagas"
        " WHERE vista_em >= ? AND nota IS NOT NULL"
        " ORDER BY nota DESC LIMIT 5",
        (desde,),
    ).fetchall()

    # julianday transforma a data num número de dias: a diferença entre
    # fechada_em e vista_em dá quantos dias a vaga ficou aberta, e o AVG tira
    # a média.
    fecharam, media_dias = banco.execute(
        "SELECT COUNT(*), AVG(julianday(fechada_em) - julianday(vista_em)) FROM vagas"
        " WHERE fechada_em >= ? AND titulo IS NOT NULL",
        (desde,),
    ).fetchone()

    total_geral = banco.execute("SELECT COUNT(*) FROM vagas").fetchone()[0]

    linhas = ["Resumo da semana"]
    total_semana = sum(quantidade for _, quantidade in por_perfil)
    if total_semana == 0:
        linhas.append("\nNenhuma vaga nova nos últimos 7 dias.")
    else:
        linhas.append(f"\n{total_semana} vaga(s) nova(s) nos últimos 7 dias:")
        for perfil, quantidade in por_perfil:
            linhas.append(f"- {perfil}: {quantidade}")

        linhas.append("\nEmpresas que mais abriram vaga:")
        for empresa, quantidade in top_empresas:
            linhas.append(f"- {empresa}: {quantidade}")

    # Só aparece quando a nota com IA estiver ligada.
    if melhores:
        linhas.append("\nAs que mais combinam com você:")
        for empresa, titulo, nota, link in melhores:
            linhas.append(f"- {nota}/10 {empresa} - {titulo}\n  {link}")

    if fecharam:
        linhas.append(f"\n{fecharam} vaga(s) fecharam na semana, depois de ficar "
                      f"abertas {media_dias:.0f} dia(s) em média.")

    linhas.append(f"\nTotal no banco desde o começo: {total_geral} vagas.")
    return "\n".join(linhas)


def main():
    banco = abrir_banco()
    texto = montar_resumo(banco)
    banco.close()
    print(texto)

    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if TOKEN_TELEGRAM and chat_id:
        enviar_telegram(chat_id, texto)
        print("-> resumo enviado no Telegram")
    else:
        print("-> Telegram não configurado, só mostrei na tela")


if __name__ == "__main__":
    main()
