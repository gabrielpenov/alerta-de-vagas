"""Gera a página docs/index.html com as vagas do banco. O GitHub Pages
publica essa pasta como site. Roda depois do vagas.py no GitHub Actions, ou
na mão:  .venv/bin/python pagina.py
"""
import html
import os

from vagas import abrir_banco, pasta

caminho_pagina = os.path.join(pasta, "docs", "index.html")


def link_seguro(link):
    # Só aceita links http/https: um link "javascript:..." vindo de um site
    # de vagas poderia rodar código na página.
    link = link or ""
    return link if link.startswith(("https://", "http://")) else "#"


def montar_pagina(banco):
    vagas = banco.execute(
        "SELECT vista_em, perfil, empresa, titulo, local, link, nota, motivo FROM vagas"
        " WHERE titulo IS NOT NULL AND fechada_em IS NULL ORDER BY vista_em DESC"
    ).fetchall()
    # As fechadas saem da lista (o link delas não funciona mais), mas contam
    # no texto do topo.
    fechadas = banco.execute(
        "SELECT COUNT(*) FROM vagas WHERE titulo IS NOT NULL AND fechada_em IS NOT NULL"
    ).fetchone()[0]
    empresas = {linha[2] for linha in vagas}
    perfis = sorted({linha[1] for linha in vagas})
    ultima = vagas[0][0][:10] if vagas else "-"

    linhas = []
    for vista_em, perfil, empresa, titulo, local, link, nota, motivo in vagas:
        # html.escape troca < > & " por códigos seguros: um título com
        # "<script>" vira texto, não código.
        data = f"{vista_em[8:10]}/{vista_em[5:7]}" if vista_em else ""
        nota_html = f'<span class="nota" title="{html.escape(motivo or "")}">{nota}/10</span>' if nota is not None else ""
        linhas.append(
            f'<tr data-perfil="{html.escape(perfil or "")}">'
            f"<td class=\"data\">{data}</td>"
            f"<td>{html.escape(empresa or '')}</td>"
            f'<td><a href="{html.escape(link_seguro(link))}" target="_blank" rel="noopener">{html.escape(titulo)}</a>'
            f"<div class=\"local\">{html.escape(local or '')}</div></td>"
            f"<td class=\"perfil\">{html.escape((perfil or '').split(' (')[0])}</td>"
            f"<td>{nota_html}</td>"
            "</tr>"
        )

    botoes = "".join(
        f'<button data-filtro="{html.escape(p)}">{html.escape(p.split(" (")[0])}</button>' for p in perfis
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alerta de vagas</title>
<style>
  :root {{ --fundo: #f6f7f9; --texto: #1d2330; --suave: #667085; --linha: #e4e7ec; --cor: #2457d6; }}
  @media (prefers-color-scheme: dark) {{
    :root {{ --fundo: #12151c; --texto: #e6e8ee; --suave: #98a2b3; --linha: #262b36; --cor: #7aa2ff; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; background: var(--fundo); color: var(--texto); }}
  main {{ max-width: 960px; margin: 0 auto; padding: 32px 16px 64px; }}
  h1 {{ margin: 0 0 4px; font-size: 26px; }}
  .sub {{ color: var(--suave); margin: 0 0 24px; }}
  .sub a {{ color: var(--cor); }}
  .controles {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px; }}
  input {{ flex: 1 1 240px; padding: 9px 12px; border: 1px solid var(--linha); border-radius: 8px; background: transparent; color: inherit; font: inherit; }}
  button {{ padding: 8px 14px; border: 1px solid var(--linha); border-radius: 8px; background: transparent; color: inherit; font: inherit; cursor: pointer; }}
  button.ativo {{ background: var(--cor); border-color: var(--cor); color: #fff; }}
  table {{ width: 100%; border-collapse: collapse; }}
  th {{ text-align: left; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; color: var(--suave); padding: 8px; border-bottom: 1px solid var(--linha); }}
  td {{ padding: 10px 8px; border-bottom: 1px solid var(--linha); vertical-align: top; }}
  td a {{ color: var(--texto); font-weight: 600; text-decoration: none; }}
  td a:hover {{ color: var(--cor); text-decoration: underline; }}
  .local, .data, .perfil {{ color: var(--suave); font-size: 13px; }}
  .data {{ white-space: nowrap; font-variant-numeric: tabular-nums; }}
  .nota {{ font-weight: 600; color: var(--cor); }}
  .vazio {{ color: var(--suave); padding: 24px 8px; }}
  @media (max-width: 600px) {{ .perfil, th:nth-child(4) {{ display: none; }} }}
</style>
</head>
<body>
<main>
  <h1>Alerta de vagas</h1>
  <p class="sub">{len(vagas)} vagas abertas em {len(empresas)} empresas{f" ({fechadas} já fecharam)" if fechadas else ""} · última em {html.escape(ultima[8:10] + "/" + ultima[5:7] + "/" + ultima[:4]) if vagas else "-"} ·
    <a href="https://github.com/gabrielpenov/alerta-de-vagas">código no GitHub</a></p>
  <div class="controles">
    <input id="busca" type="search" placeholder="Buscar por empresa, vaga ou cidade" aria-label="Buscar vagas">
    <button data-filtro="" class="ativo">Todas</button>{botoes}
  </div>
  <table>
    <thead><tr><th>Data</th><th>Empresa</th><th>Vaga</th><th>Perfil</th><th>Nota</th></tr></thead>
    <tbody id="vagas">
{chr(10).join(linhas)}
    </tbody>
  </table>
  <p class="vazio" id="vazio" hidden>Nenhuma vaga com esse filtro.</p>
</main>
<script>
  const busca = document.getElementById("busca");
  const linhas = [...document.querySelectorAll("#vagas tr")];
  let perfil = "";
  function filtrar() {{
    const termo = busca.value.toLowerCase();
    let visiveis = 0;
    for (const linha of linhas) {{
      const ok = (!perfil || linha.dataset.perfil === perfil) && linha.textContent.toLowerCase().includes(termo);
      linha.hidden = !ok;
      if (ok) visiveis++;
    }}
    document.getElementById("vazio").hidden = visiveis > 0;
  }}
  busca.addEventListener("input", filtrar);
  document.querySelectorAll("button[data-filtro]").forEach(botao => botao.addEventListener("click", () => {{
    document.querySelectorAll("button[data-filtro]").forEach(b => b.classList.remove("ativo"));
    botao.classList.add("ativo");
    perfil = botao.dataset.filtro;
    filtrar();
  }}));
</script>
</body>
</html>
"""


def main():
    banco = abrir_banco()
    pagina = montar_pagina(banco)
    banco.close()
    os.makedirs(os.path.dirname(caminho_pagina), exist_ok=True)
    with open(caminho_pagina, "w", encoding="utf-8") as arquivo:
        arquivo.write(pagina)
    print("Página gerada em", caminho_pagina)


if __name__ == "__main__":
    main()
