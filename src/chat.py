"""Etapa 4 e 5: chat com o OpenRouter usando chamada de ferramentas (sem framework de agentes).

Fluxo:  pergunta -> modelo escolhe uma ferramenta -> o Python executa -> o modelo explica o resultado.
"""
import json
import os
import time

import pandas as pd
import requests

from src import tools

URL = "https://openrouter.ai/api/v1/chat/completions"
MODELO_PADRAO = "openrouter/free"

PROMPT_SISTEMA = (
    "Você é o Data Pilot, um assistente de análise de vendas. Responda sempre em português do Brasil, "
    "de forma curta e clara.\n"
    "Regras:\n"
    "1. Para qualquer número (receita, pedidos, ticket médio, clientes, cancelamento, cidades, meses), "
    "chame uma ferramenta. Nunca calcule nem invente valores.\n"
    "2. Use apenas os números que as ferramentas retornaram e, de preferência, o campo 'formatado'.\n"
    "3. Se a ferramenta retornar erro, explique o problema ao usuário e peça o ajuste necessário.\n"
    "4. Se a pergunta não puder ser respondida por nenhuma ferramenta, diga isso com honestidade."
)


class ErroChat(Exception):
    """Erro com mensagem amigável para mostrar ao usuário."""


def _chamar_modelo(historico, api_key, modelo, post, tentativas=3):
    cabecalhos = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    corpo = {"model": modelo, "messages": historico, "tools": tools.definicoes(), "tool_choice": "auto"}
    ultimo = "erro desconhecido"
    for tentativa in range(tentativas):
        try:
            resp = post(URL, headers=cabecalhos, json=corpo, timeout=60)
        except requests.RequestException as e:
            ultimo = f"falha de conexão ({e.__class__.__name__})"
        else:
            if resp.status_code == 200:
                dados = resp.json()
                if dados.get("choices"):
                    return dados["choices"][0]["message"]
                ultimo = "resposta vazia do modelo"
            elif resp.status_code in (401, 403):
                raise ErroChat("Chave do OpenRouter inválida ou sem permissão. Confira o arquivo .env.")
            else:
                ultimo = f"HTTP {resp.status_code}"  # 429 (limite do modelo gratuito) e 5xx: tenta de novo
        if tentativa < tentativas - 1:
            time.sleep(2 * (tentativa + 1))
    raise ErroChat(f"O modelo não respondeu ({ultimo}). Modelos gratuitos têm limite de uso; tente de novo em instantes.")


def conversar(mensagens: list[dict], df: pd.DataFrame, api_key: str | None = None,
              modelo: str | None = None, max_voltas: int = 4, post=requests.post):
    """Devolve (texto_da_resposta, lista_de_ferramentas_chamadas)."""
    api_key = api_key or os.getenv("OPENROUTER_API_KEY")
    modelo = modelo or os.getenv("OPENROUTER_MODEL", MODELO_PADRAO)
    if not api_key:
        raise ErroChat("Chave do OpenRouter não encontrada. Crie o arquivo .env (veja .env.example).")

    historico = [{"role": "system", "content": PROMPT_SISTEMA}] + list(mensagens)
    chamadas = []

    for _ in range(max_voltas):
        msg = _chamar_modelo(historico, api_key, modelo, post)
        pedidos = msg.get("tool_calls")
        if not pedidos:
            return (msg.get("content") or "").strip(), chamadas

        historico.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": pedidos})
        for pedido in pedidos:
            nome = pedido["function"]["name"]
            try:
                argumentos = json.loads(pedido["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                argumentos = {}
            resultado = tools.executar(nome, argumentos, df)
            chamadas.append({"ferramenta": nome, "argumentos": argumentos, "resultado": resultado})
            historico.append({"role": "tool", "tool_call_id": pedido.get("id", nome),
                              "content": json.dumps(resultado, ensure_ascii=False)})

    raise ErroChat("O modelo não conseguiu concluir a resposta. Tente reformular a pergunta.")
