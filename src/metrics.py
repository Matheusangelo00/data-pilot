"""Etapa 2: uma função por pergunta de negócio.

Regra: receita, pedidos, ticket médio, clientes e receita por cliente usam só
pedidos CONCLUÍDOS. A taxa de cancelamento é cancelados / todos os pedidos.
"""
import pandas as pd

from src.prepare import normalizar

TODAS = {"", "todas", "todos", "all", "tudo"}


def filtrar(df: pd.DataFrame, categoria=None, data_inicio=None, data_fim=None) -> pd.DataFrame:
    """Filtros opcionais. Datas inválidas levantam ValueError."""
    saida = df
    if categoria and normalizar(categoria) not in TODAS:
        saida = saida[saida["categoria"].map(normalizar) == normalizar(categoria)]
    if data_inicio:
        saida = saida[saida["data_pedido"] >= pd.Timestamp(data_inicio)]
    if data_fim:
        saida = saida[saida["data_pedido"] <= pd.Timestamp(data_fim)]
    return saida


def concluidos(df: pd.DataFrame) -> pd.DataFrame:
    return df[df["status"] == "concluido"]


def receita_total(df: pd.DataFrame) -> float:
    return float(concluidos(df)["receita"].sum())


def total_pedidos(df: pd.DataFrame) -> int:
    return int(len(concluidos(df)))


def ticket_medio(df: pd.DataFrame) -> float:
    c = concluidos(df)
    return float(c["receita"].sum() / len(c)) if len(c) else 0.0


def clientes_unicos(df: pd.DataFrame) -> int:
    return int(concluidos(df)["id_cliente"].nunique())


def taxa_cancelamento(df: pd.DataFrame) -> float:
    return float((df["status"] == "cancelado").sum() / len(df)) if len(df) else 0.0


def receita_media_por_cliente(df: pd.DataFrame) -> float:  # melhoria 1 (métrica nova)
    c = concluidos(df)
    n = c["id_cliente"].nunique()
    return float(c["receita"].sum() / n) if n else 0.0


def receita_por_mes(df: pd.DataFrame) -> pd.DataFrame:
    c = concluidos(df)
    serie = c.groupby(c["data_pedido"].dt.to_period("M"))["receita"].sum()
    return pd.DataFrame({"mes": serie.index.astype(str), "receita": serie.values.round(2)})


def top_cidades(df: pd.DataFrame, n: int = 5) -> pd.DataFrame:  # melhoria 2 (gráfico novo)
    c = concluidos(df)
    serie = c.groupby("cidade")["receita"].sum().sort_values(ascending=False).head(n)
    return pd.DataFrame({"cidade": serie.index, "receita": serie.values.round(2)})


# ---------- formatação em português ----------
def brl(valor: float) -> str:
    return "R$ " + f"{valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(valor: float) -> str:
    return f"{valor * 100:.1f}".replace(".", ",") + "%"
