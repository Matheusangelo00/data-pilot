"""Gera um data/sales.csv FICTÍCIO, propositalmente "sujo", para o Data Pilot.

Problemas colocados de propósito (para a etapa de limpeza ter o que fazer):
  - datas como texto no formato DD/MM/AAAA;
  - status escritos de formas diferentes ("Concluído", "concluido ", "CANCELADO"...);
  - linhas duplicadas.

Uso:  python scripts/generate_sample_data.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_PEDIDOS = 3000
N_CLIENTES = 600
SAIDA = Path(__file__).resolve().parent.parent / "data" / "sales.csv"

CATALOGO = {
    "Eletrônicos": [("Fone Bluetooth", 180), ("Smartwatch", 450), ("Carregador Turbo", 90), ("Caixa de Som", 260)],
    "Casa": [("Jogo de Panelas", 320), ("Aspirador Robô", 900), ("Luminária LED", 70), ("Cafeteira", 210)],
    "Moda": [("Tênis Esportivo", 280), ("Jaqueta", 340), ("Camiseta", 60), ("Mochila", 150)],
    "Esporte": [("Bola de Futebol", 80), ("Halteres", 120), ("Tapete de Yoga", 95), ("Garrafa Térmica", 55)],
    "Livros": [("Romance", 45), ("Livro Técnico", 120), ("Infantil", 38), ("Box Coleção", 210)],
}
PESO_CATEGORIA = [0.25, 0.20, 0.25, 0.15, 0.15]

CIDADES = ["São Paulo", "Rio de Janeiro", "Belo Horizonte", "Recife", "Curitiba",
           "Porto Alegre", "Salvador", "Fortaleza", "Brasília", "Goiânia"]
PESO_CIDADE = [0.28, 0.18, 0.10, 0.08, 0.08, 0.07, 0.07, 0.06, 0.05, 0.03]

# Mais vendas no fim do ano (Black Friday / Natal)
PESO_MES = np.array([1, 1, 1.05, 1, 1.1, 1, 0.95, 1, 1.05, 1.15, 1.5, 1.7])

VARIANTES_STATUS = {
    "concluido": ["Concluído", "concluido", "Concluido ", "CONCLUÍDO", " concluído"],
    "cancelado": ["Cancelado", "cancelado", "CANCELADO", "Cancelado "],
    "pendente": ["Pendente", "pendente", "PENDENTE"],
}


def gerar() -> pd.DataFrame:
    rng = np.random.default_rng(SEED)

    clientes = [f"C{i:04d}" for i in range(1, N_CLIENTES + 1)]
    cidade_do_cliente = dict(zip(clientes, rng.choice(CIDADES, size=N_CLIENTES, p=PESO_CIDADE)))

    linhas = []
    categorias = list(CATALOGO)
    for i in range(1, N_PEDIDOS + 1):
        categoria = rng.choice(categorias, p=PESO_CATEGORIA)
        produto, preco_base = CATALOGO[categoria][rng.integers(len(CATALOGO[categoria]))]
        cliente = clientes[rng.integers(N_CLIENTES)]
        mes = rng.choice(12, p=PESO_MES / PESO_MES.sum()) + 1
        dia = rng.integers(1, 29)
        status = rng.choice(list(VARIANTES_STATUS), p=[0.82, 0.10, 0.08])
        linhas.append({
            "id_pedido": f"P{i:05d}",
            "data_pedido": f"{dia:02d}/{mes:02d}/2025",
            "id_cliente": cliente,
            "cidade": cidade_do_cliente[cliente],
            "categoria": categoria,
            "produto": produto,
            "quantidade": int(rng.choice([1, 2, 3, 4], p=[0.60, 0.25, 0.10, 0.05])),
            "preco_unitario": round(float(preco_base * rng.uniform(0.9, 1.1)), 2),
            "status": rng.choice(VARIANTES_STATUS[status]),
        })

    df = pd.DataFrame(linhas)
    duplicadas = df.sample(45, random_state=SEED)          # linhas repetidas de propósito
    df = pd.concat([df, duplicadas], ignore_index=True)
    return df.sample(frac=1, random_state=SEED).reset_index(drop=True)


if __name__ == "__main__":
    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    gerar().to_csv(SAIDA, index=False, encoding="utf-8")
    print(f"Arquivo gerado: {SAIDA}")
