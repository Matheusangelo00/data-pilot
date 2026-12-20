# Data Pilot: painel de vendas que conversa

Aplicação em Python com dois menus:

- **Painel:** cards com receita total, pedidos, ticket médio, clientes únicos, taxa de cancelamento e receita média por cliente, mais gráficos de receita por mês e das 5 cidades que mais vendem, com filtro por categoria.
- **Conversa com os dados:** você pergunta em português e um modelo de linguagem (via OpenRouter) **escolhe qual função chamar** para responder.

**A regra que segura tudo: o Python calcula, a IA só explica.** O modelo nunca faz conta nem inventa número: ele pede uma ferramenta, o código executa e devolve o resultado, e o modelo apenas escreve a resposta com esse resultado. Por isso dá para usar um modelo gratuito.

## De onde vêm os dados

O arquivo `data/sales.csv` é um **conjunto de dados fictício**, gerado por `scripts/generate_sample_data.py` (semente fixa, então sempre sai igual). Ele tem 3.045 linhas brutas de pedidos de 2025, com problemas colocados de propósito para a limpeza ter o que fazer: datas como texto (`DD/MM/AAAA`), status escritos de formas diferentes (`Concluído`, `concluido `, `CANCELADO`...) e 45 linhas duplicadas.

Colunas: `id_pedido`, `data_pedido`, `id_cliente`, `cidade`, `categoria`, `produto`, `quantidade`, `preco_unitario`, `status`.

Para usar outra planilha de vendas, basta ela ter essas colunas (ou ajustar os nomes em `src/prepare.py`).

## Como a aplicação está organizada

```
app.py                         painel Streamlit + chat
src/prepare.py                 limpeza: datas, status, duplicados, receita; salva sales_clean.csv
src/metrics.py                 uma função por pergunta de negócio
src/tools.py                   ferramentas (nome, descrição, parâmetros) que o modelo pode chamar
src/chat.py                    conversa com o OpenRouter e execução das ferramentas
scripts/generate_sample_data.py  gera o sales.csv de exemplo
tests/test_data_pilot.py       testes automáticos
data/sales.csv                 dado bruto (fictício)
data/sales_clean.csv           dado limpo (separador ";" e vírgula decimal)
.env.example                   modelo do arquivo de configuração
```

**Limpeza (`src/prepare.py`):** converte as datas, padroniza o status em `concluido`, `cancelado` e `pendente`, remove duplicados (linhas idênticas e ids repetidos), cria a coluna `receita = quantidade × preco_unitario` e salva `sales_clean.csv` com `;` como separador e vírgula como decimal. A leitura usa os mesmos parâmetros.

**Métricas (`src/metrics.py`):** receita, pedidos, ticket médio, clientes únicos e receita média por cliente consideram **somente pedidos concluídos**. A taxa de cancelamento é cancelados dividido por todos os pedidos.

## Como instalar e rodar

```bash
# 1. clonar e entrar na pasta
git clone https://github.com/Matheusangelo00/data-pilot.git
cd data-pilot

# 2. ambiente virtual (opcional, recomendado)
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. dependências
pip install -r requirements.txt

# 4. configurar a chave do OpenRouter (veja abaixo)
cp .env.example .env             # Windows: copy .env.example .env

# 5. rodar (e não "python app.py")
streamlit run app.py
```

O painel funciona **sem** chave. A chave só é necessária no menu de conversa.

### Configurando o `.env`

1. Crie uma conta em [openrouter.ai](https://openrouter.ai) e gere uma chave em *Keys*.
2. Abra o arquivo `.env` e preencha:
   ```
   OPENROUTER_API_KEY=sua_chave_aqui
   OPENROUTER_MODEL=openrouter/free
   ```
3. O `.env` está no `.gitignore`: **só o `.env.example` é versionado**. Nunca publique sua chave.

> Modelos gratuitos têm limite de uso e velocidade variável, então uma resposta pode falhar de vez em quando. O app tenta de novo e, se não der, mostra uma mensagem explicando. Se trocar de modelo, confirme no OpenRouter que ele suporta **chamada de ferramentas** (*tool calling*).

## Ferramentas que o modelo pode chamar

Todas aceitam os filtros opcionais `categoria`, `data_inicio` e `data_fim` (formato `AAAA-MM-DD`).

| Ferramenta | Para que serve |
|---|---|
| `obter_receita_total` | Receita de pedidos concluídos |
| `obter_total_pedidos` | Número de pedidos concluídos |
| `obter_ticket_medio` | Receita por pedido |
| `obter_clientes_unicos` | Clientes diferentes com pedidos concluídos |
| `obter_taxa_cancelamento` | % de pedidos cancelados |
| `obter_receita_media_por_cliente` | **(nova)** Receita por cliente |
| `obter_receita_por_mes` | Série mensal de receita |
| `obter_top_cidades` | **(nova)** Ranking de cidades; parâmetro extra `n` (1 a 10) |

O modelo escolhe a ferramenta lendo a **descrição** de cada uma, então as descrições dizem em que tipo de pergunta usar e como a ferramenta difere das parecidas (por exemplo, ticket médio é por pedido, e receita média por cliente é por cliente). Se uma ferramenta não for escolhida quando deveria, o primeiro lugar para olhar é a descrição dela em `src/tools.py`.

Cada resposta do chat mostra, em "Ferramentas usadas", qual função foi chamada, com quais argumentos e o que ela devolveu.

## A melhoria que escolhi

Fiz as quatro direções sugeridas, em pequeno:

1. **Métrica nova:** receita média por cliente (card no painel e ferramenta no chat).
2. **Gráfico novo:** as 5 cidades que mais vendem.
3. **Intenção nova com parâmetro:** período de datas (`data_inicio`/`data_fim`) e categoria em todas as ferramentas, e `n` em `obter_top_cidades`. Exemplo: "Qual a receita de março de 2025?" ou "Quais as 3 cidades que mais vendem em Moda?".
4. **Portfólio:** este README, testes automáticos e prints.

## Números do painel (dados de exemplo)

Com "Todas" as categorias, o painel mostra:

| Métrica | Valor |
|---|---|
| Receita total | R$ 845.961,17 |
| Pedidos | 2.479 |
| Ticket médio | R$ 341,25 |
| Clientes únicos | 587 |
| Taxa de cancelamento | 10,2% |
| Receita média por cliente | R$ 1.441,16 |

Um teste automático garante que o chat usa as **mesmas funções** do painel, então os números batem.

## Testes

```bash
pip install pytest
pytest
```

Os 19 testes cobrem a limpeza, cada métrica (conferida contra um cálculo direto), as ferramentas (filtros, erros e datas inválidas), o chat com o OpenRouter simulado (chamada de ferramenta, chave ausente, chave inválida, limite de uso) e o carregamento do painel.

<!--
ADICIONE OS PRINTS (depois de rodar o app):
1. crie a pasta docs/ e salve ali: painel.png e chat.png
2. apague as marcas de comentário desta seção para os prints aparecerem

## Prints

![Painel](docs/painel.png)
![Conversa](docs/chat.png)
-->

## Tecnologias

Python, pandas, Streamlit, Plotly, OpenRouter (API), python-dotenv, pytest.
