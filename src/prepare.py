"""Etapa 1: preparar o dado (limpeza) e salvar o arquivo limpo."""
import unicodedata
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_BRUTO = RAIZ / "data" / "sales.csv"
ARQUIVO_LIMPO = RAIZ / "data" / "sales_clean.csv"


def normalizar(texto: str) -> str:
    """minúsculas, sem acento e sem espaços nas pontas (usado em comparações)."""
    texto = unicodedata.normalize("NFKD", str(texto)).encode("ascii", "ignore").decode()
    return texto.strip().lower()


def padronizar_status(valor: str) -> str:
    v = normalizar(valor)
    if v.startswith("conclu"):
        return "concluido"
    if v.startswith("cancel"):
        return "cancelado"
    if v.startswith("pend"):
        return "pendente"
    return "desconhecido"


def limpar(bruto: pd.DataFrame) -> pd.DataFrame:
    df = bruto.copy()
    df.columns = [c.strip().lower() for c in df.columns]

    # 1) datas: texto DD/MM/AAAA -> datetime (datas inválidas viram NaT e saem)
    df["data_pedido"] = pd.to_datetime(df["data_pedido"], format="%d/%m/%Y", errors="coerce")
    df = df.dropna(subset=["data_pedido"])

    # 2) texto: tira espaços sobrando e padroniza o status
    for coluna in ["id_cliente", "cidade", "categoria", "produto"]:
        df[coluna] = df[coluna].astype(str).str.strip()
    df["status"] = df["status"].map(padronizar_status)

    # 3) duplicados: linhas idênticas e pedidos repetidos pelo id
    df = df.drop_duplicates().drop_duplicates(subset="id_pedido")

    # 4) receita de cada pedido
    df["receita"] = (df["quantidade"] * df["preco_unitario"]).round(2)
    return df.reset_index(drop=True)


def salvar_limpo(df: pd.DataFrame, caminho: Path = ARQUIVO_LIMPO) -> None:
    # separador ";" e vírgula como decimal (padrão brasileiro)
    df.to_csv(caminho, sep=";", decimal=",", index=False, date_format="%Y-%m-%d")


def ler_limpo(caminho: Path = ARQUIVO_LIMPO) -> pd.DataFrame:
    return pd.read_csv(caminho, sep=";", decimal=",", parse_dates=["data_pedido"])


def carregar_dados() -> pd.DataFrame:
    """Lê o arquivo limpo; se ainda não existir, cria a partir do bruto."""
    if not ARQUIVO_LIMPO.exists():
        salvar_limpo(limpar(pd.read_csv(ARQUIVO_BRUTO)))
    return ler_limpo()


if __name__ == "__main__":
    bruto = pd.read_csv(ARQUIVO_BRUTO)
    limpo = limpar(bruto)
    salvar_limpo(limpo)
    print(f"Linhas brutas: {len(bruto)} | linhas limpas: {len(limpo)}")
    print(limpo["status"].value_counts().to_string())
    print(f"Arquivo salvo em: {ARQUIVO_LIMPO}")
