import json

import pandas as pd
import pytest

from src import metrics as m
from src import tools
from src.chat import ErroChat, conversar
from src.prepare import ARQUIVO_BRUTO, ler_limpo, limpar, salvar_limpo


@pytest.fixture(scope="module")
def bruto():
    return pd.read_csv(ARQUIVO_BRUTO)


@pytest.fixture(scope="module")
def df(bruto):
    return limpar(bruto)


# ---------------- limpeza ----------------
def test_remove_duplicados(bruto, df):
    assert len(bruto) > len(df)
    assert df["id_pedido"].is_unique


def test_status_padronizado(df):
    assert set(df["status"]) == {"concluido", "cancelado", "pendente"}


def test_datas_e_receita(df):
    assert pd.api.types.is_datetime64_any_dtype(df["data_pedido"])
    assert (df["receita"] == (df["quantidade"] * df["preco_unitario"]).round(2)).all()


def test_salvar_e_ler_com_ponto_e_virgula(df, tmp_path):
    arq = tmp_path / "limpo.csv"
    salvar_limpo(df, arq)
    assert ";" in arq.read_text().splitlines()[0]
    lido = ler_limpo(arq)
    assert len(lido) == len(df)
    assert lido["receita"].sum() == pytest.approx(df["receita"].sum())


# ---------------- métricas (conferidas à mão) ----------------
def test_metricas_so_com_concluidos(df):
    c = df[df["status"] == "concluido"]
    assert m.receita_total(df) == pytest.approx(c["receita"].sum())
    assert m.total_pedidos(df) == len(c)
    assert m.ticket_medio(df) == pytest.approx(c["receita"].sum() / len(c))
    assert m.clientes_unicos(df) == c["id_cliente"].nunique()
    assert m.receita_media_por_cliente(df) == pytest.approx(c["receita"].sum() / c["id_cliente"].nunique())


def test_taxa_cancelamento(df):
    assert m.taxa_cancelamento(df) == pytest.approx((df["status"] == "cancelado").mean())


def test_receita_por_mes_soma_o_total(df):
    assert m.receita_por_mes(df)["receita"].sum() == pytest.approx(m.receita_total(df), abs=0.5)


def test_filtro_de_categoria_ignora_acento_e_caixa(df):
    assert m.receita_total(m.filtrar(df, "eletronicos")) == pytest.approx(m.receita_total(m.filtrar(df, "Eletrônicos")))
    assert m.receita_total(m.filtrar(df, "Todas")) == pytest.approx(m.receita_total(df))


def test_top_cidades_ordenado(df):
    top = m.top_cidades(df, 5)
    assert len(top) == 5 and list(top["receita"]) == sorted(top["receita"], reverse=True)


def test_formatacao():
    assert m.brl(1234567.891) == "R$ 1.234.567,89"
    assert m.pct(0.1234) == "12,3%"


# ---------------- ferramentas ----------------
def test_numero_do_chat_igual_ao_do_painel(df):
    assert tools.executar("obter_receita_total", {}, df)["receita_total"] == pytest.approx(round(m.receita_total(df), 2))
    r = tools.executar("obter_ticket_medio", {"categoria": "Moda"}, df)
    assert r["ticket_medio"] == pytest.approx(round(m.ticket_medio(m.filtrar(df, "Moda")), 2))


def test_ferramenta_com_periodo(df):
    r = tools.executar("obter_receita_total", {"data_inicio": "2025-03-01", "data_fim": "2025-03-31"}, df)
    esperado = m.receita_total(m.filtrar(df, None, "2025-03-01", "2025-03-31"))
    assert r["receita_total"] == pytest.approx(round(esperado, 2))
    assert r["filtros"] == {"data_inicio": "2025-03-01", "data_fim": "2025-03-31"}


def test_erros_viram_mensagem_nao_excecao(df):
    assert "erro" in tools.executar("obter_receita_total", {"categoria": "Carros"}, df)
    assert "erro" in tools.executar("obter_receita_total", {"data_inicio": "ontem"}, df)
    assert "erro" in tools.executar("nao_existe", {}, df)
    assert "erro" not in tools.executar("obter_top_cidades", {"n": 3}, df)


def test_definicoes_tem_nome_descricao_parametros():
    defs = tools.definicoes()
    assert len(defs) == len(tools.REGISTRO)
    for d in defs:
        f = d["function"]
        assert f["name"] and len(f["description"]) > 30 and f["parameters"]["type"] == "object"


# ---------------- chat (OpenRouter simulado) ----------------
class Resp:
    def __init__(self, status, corpo=None):
        self.status_code, self._corpo = status, corpo or {}

    def json(self):
        return self._corpo


def test_chat_executa_ferramenta_e_responde(df):
    chamadas_feitas = []

    def post_falso(url, headers, json, timeout):
        chamadas_feitas.append(json)
        if len(chamadas_feitas) == 1:   # 1ª volta: o modelo pede a ferramenta
            msg = {"role": "assistant", "content": None, "tool_calls": [
                {"id": "c1", "type": "function",
                 "function": {"name": "obter_receita_total", "arguments": "{\"categoria\": \"Moda\"}"}}]}
        else:                           # 2ª volta: o modelo explica o resultado
            ultimo = [x for x in json["messages"] if x["role"] == "tool"][-1]
            msg = {"role": "assistant", "content": "Receita de Moda: " + __import__("json").loads(ultimo["content"])["formatado"]}
        return Resp(200, {"choices": [{"message": msg}]})

    texto, chamadas = conversar([{"role": "user", "content": "Receita de Moda?"}], df,
                                api_key="x", modelo="teste", post=post_falso)
    assert chamadas[0]["ferramenta"] == "obter_receita_total"
    assert m.brl(m.receita_total(m.filtrar(df, "Moda"))) in texto
    assert "tools" in chamadas_feitas[0]


def test_chat_sem_chave(df, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ErroChat):
        conversar([{"role": "user", "content": "oi"}], df)


def test_chat_limite_429_vira_erro_amigavel(df, monkeypatch):
    monkeypatch.setattr("src.chat.time.sleep", lambda s: None)
    with pytest.raises(ErroChat, match="limite"):
        conversar([{"role": "user", "content": "oi"}], df, api_key="x",
                  post=lambda *a, **k: Resp(429))


def test_chat_chave_invalida(df):
    with pytest.raises(ErroChat, match="inválida"):
        conversar([{"role": "user", "content": "oi"}], df, api_key="x", post=lambda *a, **k: Resp(401))


# ---------------- app ----------------
def test_app_painel_roda_sem_erro():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest
    app = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(str(app), default_timeout=60).run()
    assert not at.exception
    assert len(at.metric) == 6
