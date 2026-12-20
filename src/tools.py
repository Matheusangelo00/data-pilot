"""Etapa 5: ferramentas que o modelo pode chamar.

Cada ferramenta tem nome, descrição e parâmetros. O modelo LÊ a descrição para
decidir qual chamar; o Python é quem calcula. O resultado volta com o número
bruto e o texto já formatado em português, para o modelo não precisar formatar.
"""
import pandas as pd

from src import metrics as m

# parâmetros opcionais aceitos por todas as ferramentas
FILTROS = {
    "categoria": {
        "type": "string",
        "description": "Filtra por categoria de produto (ex.: Eletrônicos, Casa, Moda, Esporte, Livros). "
                       "Omita para considerar todas as categorias.",
    },
    "data_inicio": {
        "type": "string",
        "description": "Data inicial do período, no formato AAAA-MM-DD (ex.: 2025-03-01). Opcional.",
    },
    "data_fim": {
        "type": "string",
        "description": "Data final do período, no formato AAAA-MM-DD (ex.: 2025-03-31). Opcional.",
    },
}


def _escalar(nome_valor, valor, texto):
    return {nome_valor: valor, "formatado": texto}


def _f_receita_total(d, **_):
    v = m.receita_total(d)
    return _escalar("receita_total", round(v, 2), m.brl(v))


def _f_total_pedidos(d, **_):
    v = m.total_pedidos(d)
    return _escalar("total_pedidos", v, f"{v:,}".replace(",", "."))


def _f_ticket_medio(d, **_):
    v = m.ticket_medio(d)
    return _escalar("ticket_medio", round(v, 2), m.brl(v))


def _f_clientes_unicos(d, **_):
    v = m.clientes_unicos(d)
    return _escalar("clientes_unicos", v, f"{v:,}".replace(",", "."))


def _f_taxa_cancelamento(d, **_):
    v = m.taxa_cancelamento(d)
    return _escalar("taxa_cancelamento", round(v, 4), m.pct(v))


def _f_receita_media_por_cliente(d, **_):
    v = m.receita_media_por_cliente(d)
    return _escalar("receita_media_por_cliente", round(v, 2), m.brl(v))


def _f_receita_por_mes(d, **_):
    tabela = m.receita_por_mes(d)
    return {"meses": [{"mes": r.mes, "receita": float(r.receita), "formatado": m.brl(r.receita)}
                      for r in tabela.itertuples()]}


def _f_top_cidades(d, n=5, **_):
    n = max(1, min(int(n), 10))
    tabela = m.top_cidades(d, n)
    return {"cidades": [{"cidade": r.cidade, "receita": float(r.receita), "formatado": m.brl(r.receita)}
                        for r in tabela.itertuples()]}


# nome -> (descrição para o modelo, função, parâmetros extras)
REGISTRO = {
    "obter_receita_total": (
        "Retorna a receita total (soma de vendas de pedidos concluídos). Use para perguntas como "
        "'quanto vendemos?', 'qual o faturamento?' ou 'qual a receita?'.",
        _f_receita_total, {}),
    "obter_total_pedidos": (
        "Retorna o número de pedidos concluídos. Use para 'quantos pedidos tivemos?' ou 'quantas vendas?'.",
        _f_total_pedidos, {}),
    "obter_ticket_medio": (
        "Retorna o ticket médio: receita dividida pelo número de pedidos concluídos. "
        "Use para 'qual o valor médio por pedido?' ou 'ticket médio'.",
        _f_ticket_medio, {}),
    "obter_clientes_unicos": (
        "Retorna quantos clientes diferentes fizeram pedidos concluídos. "
        "Use para 'quantos clientes compraram?' ou 'base de clientes ativa'.",
        _f_clientes_unicos, {}),
    "obter_taxa_cancelamento": (
        "Retorna a porcentagem de pedidos cancelados sobre todos os pedidos. "
        "Use para 'qual a taxa de cancelamento?' ou 'quantos % cancelaram?'.",
        _f_taxa_cancelamento, {}),
    "obter_receita_media_por_cliente": (
        "Retorna a receita média por cliente: receita total dividida pelo número de clientes únicos "
        "com pedidos concluídos. Use para 'quanto cada cliente gasta em média?', 'receita por cliente' "
        "ou 'gasto médio por cliente'. Diferente do ticket médio, que é por pedido.",
        _f_receita_media_por_cliente, {}),
    "obter_receita_por_mes": (
        "Retorna a receita de cada mês (série mensal). Use para 'como foi a evolução das vendas?', "
        "'qual o melhor mês?' ou 'receita mês a mês'.",
        _f_receita_por_mes, {}),
    "obter_top_cidades": (
        "Retorna as cidades que mais geraram receita, em ordem decrescente. "
        "Use para 'quais cidades mais vendem?' ou 'ranking de cidades'.",
        _f_top_cidades,
        {"n": {"type": "integer", "description": "Quantas cidades listar (1 a 10). Padrão: 5."}}),
}


def definicoes() -> list[dict]:
    """Lista de ferramentas no formato que o OpenRouter/OpenAI espera."""
    lista = []
    for nome, (descricao, _, extras) in REGISTRO.items():
        lista.append({
            "type": "function",
            "function": {
                "name": nome,
                "description": descricao,
                "parameters": {"type": "object", "properties": {**FILTROS, **extras}, "required": []},
            },
        })
    return lista


def executar(nome: str, argumentos: dict | None, df: pd.DataFrame) -> dict:
    """Executa a ferramenta pedida pelo modelo. Nunca levanta erro: devolve {'erro': ...}."""
    if nome not in REGISTRO:
        return {"erro": f"Ferramenta desconhecida: {nome}"}
    argumentos = argumentos if isinstance(argumentos, dict) else {}
    _, funcao, extras = REGISTRO[nome]

    categoria = argumentos.get("categoria")
    if categoria and m.normalizar(categoria) not in m.TODAS:
        validas = sorted(df["categoria"].unique())
        if m.normalizar(categoria) not in {m.normalizar(c) for c in validas}:
            return {"erro": f"Categoria '{categoria}' não existe. Categorias válidas: {', '.join(validas)}."}

    try:
        recorte = m.filtrar(df, categoria, argumentos.get("data_inicio"), argumentos.get("data_fim"))
    except (ValueError, TypeError):
        return {"erro": "Data inválida. Use o formato AAAA-MM-DD."}

    extras_validos = {k: v for k, v in argumentos.items() if k in extras}
    try:
        resultado = funcao(recorte, **extras_validos)
    except (ValueError, TypeError):
        return {"erro": "Parâmetros inválidos para esta ferramenta."}

    resultado["filtros"] = {k: argumentos.get(k) for k in FILTROS if argumentos.get(k)}
    return resultado
