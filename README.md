# Dashboard COVID-19 — Streamlit + Snowflake

Dashboard interativo de dados da pandemia de COVID-19, construído com Streamlit e Snowflake, usando o
dataset público da [Our World in Data (OWID)](https://github.com/owid/covid-19-data).

Atividade prática da disciplina de Ciência de Dados — UNICAMP.

## O que o app faz

- Baixa o CSV público da OWID, filtra por país e período, e grava os dados em uma tabela no Snowflake.
- Lê os dados de volta do Snowflake para alimentar o dashboard.
- Exibe:
  - 3 KPIs (total de casos, total de óbitos, número de países analisados)
  - Filtros interativos de país e período
  - 4 visualizações: evolução de novos casos por país, total de óbitos por país, proporção de pessoas
    vacinadas por país, e relação entre população e total de casos
  - Aba de dados brutos com exportação em CSV
  - Aba de consulta SQL livre direto no Snowflake

## Países e período analisados

Brasil, Estados Unidos, Índia, Alemanha, África do Sul e Japão — de 01/01/2021 a agosto de 2024.
Uma observação sobre os dados está em [`descricao_analise.txt`](descricao_analise.txt).

## Como rodar localmente

1. Instale as dependências:
   ```
   pip install -r requirements.txt
   ```
2. Crie o arquivo `.streamlit/secrets.toml` com suas credenciais do Snowflake:
   ```toml
   [snowflake]
   user = "SEU_USUARIO"
   password = "SUA_SENHA"
   account = "SEU_ACCOUNT_IDENTIFIER"
   warehouse = "COMPUTE_WH"
   database = "TEST_DB"
   schema = "PUBLIC"
   role = "ACCOUNTADMIN"
   ```
   Esse arquivo nunca deve ser commitado (já está no `.gitignore`).
3. Rode o app:
   ```
   streamlit run covid_dashboard.py
   ```
4. Na barra lateral, clique em "Carregar Dados no Snowflake" (uma vez, ou quando quiser atualizar os
   dados) e depois em "Carregar Dashboard".

## Fonte dos dados

Our World in Data (OWID) — [owid/covid-19-data](https://github.com/owid/covid-19-data), GitHub.
