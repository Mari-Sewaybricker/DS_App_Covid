import platform
if platform.system() == "Windows":
    # Evita um bug de compatibilidade do snowflake-connector-python no Windows
    # que tenta ler informação de libc do executável do Python e falha.
    platform.libc_ver = lambda *args, **kwargs: ("", "")

import streamlit as st
import pandas as pd
import plotly.express as px
from snowflake.snowpark import Session
from datetime import datetime

st.set_page_config(page_title="Dashboard COVID-19", page_icon="🦠", layout="wide")

CSV_URL = "https://raw.githubusercontent.com/owid/covid-19-data/master/public/data/owid-covid-data.csv"
TABLE_NAME = "COVID_DATA"
PAISES_PADRAO = ["Brazil", "United States", "India", "Germany", "South Africa", "Japan"]

connection_parameters = {
    "user": st.secrets["snowflake"]["user"],
    "password": st.secrets["snowflake"]["password"],
    "account": st.secrets["snowflake"]["account"],
    "warehouse": st.secrets["snowflake"]["warehouse"],
    "database": st.secrets["snowflake"]["database"],
    "schema": st.secrets["snowflake"]["schema"],
    "role": st.secrets["snowflake"]["role"],
}


def get_session():
    session = Session.builder.configs(connection_parameters).create()
    db = connection_parameters["database"]
    schema = connection_parameters["schema"]
    session.sql(f"CREATE DATABASE IF NOT EXISTS {db}").collect()
    session.sql(f"CREATE SCHEMA IF NOT EXISTS {db}.{schema}").collect()
    session.sql(f"USE DATABASE {db}").collect()
    session.sql(f"USE SCHEMA {schema}").collect()
    return session


def carregar_csv_filtrado(paises, data_inicio):
    df = pd.read_csv(CSV_URL)
    df = df[df["location"].isin(paises)]
    df = df[df["date"] >= data_inicio]
    colunas = [
        "iso_code", "continent", "location", "date",
        "total_cases", "new_cases", "total_deaths", "new_deaths",
        "population", "people_vaccinated", "people_fully_vaccinated",
    ]
    df = df[colunas]
    return df


st.sidebar.header("⚙️ Configuração dos Dados")
paises_selecionados = st.sidebar.multiselect(
    "Países para carregar no Snowflake",
    options=PAISES_PADRAO + ["Brazil", "United States", "India", "Germany", "South Africa", "Japan", "France", "Italy", "Canada", "Argentina"],
    default=PAISES_PADRAO,
)
data_inicio = st.sidebar.date_input("Carregar dados a partir de", value=datetime(2021, 1, 1))

if st.sidebar.button("📥 Carregar Dados no Snowflake"):
    with st.spinner("Baixando CSV e gravando no Snowflake..."):
        try:
            df = carregar_csv_filtrado(paises_selecionados, str(data_inicio))
            session = get_session()
            session.write_pandas(
                df,
                TABLE_NAME,
                auto_create_table=True,
                overwrite=True,
            )
            session.close()
            st.sidebar.success(f"{len(df)} linhas carregadas na tabela {TABLE_NAME}.")
        except Exception as e:
            st.sidebar.error(f"Erro ao carregar dados: {e}")

if st.sidebar.button("📊 Carregar Dashboard"):
    with st.spinner("Lendo dados do Snowflake..."):
        try:
            session = get_session()
            df = session.table(TABLE_NAME).to_pandas()
            session.close()
            df.columns = [c.lower() for c in df.columns]
            st.session_state["covid_df"] = df
            st.sidebar.success("Dashboard atualizado.")
        except Exception as e:
            st.sidebar.error(f"Erro ao ler dados: {e}")

st.title("🦠 Dashboard COVID-19 — Our World in Data")

if "covid_df" not in st.session_state:
    st.info("Use os botões na barra lateral para carregar os dados no Snowflake e depois carregar o dashboard.")
    st.stop()

df = st.session_state["covid_df"].copy()
df["date"] = pd.to_datetime(df["date"])

st.subheader("🔎 Filtros")
col_f1, col_f2 = st.columns(2)
with col_f1:
    paises_filtro = st.multiselect(
        "Países", options=sorted(df["location"].unique()), default=sorted(df["location"].unique())
    )
with col_f2:
    data_min, data_max = df["date"].min().date(), df["date"].max().date()
    periodo = st.slider(
        "Período", min_value=data_min, max_value=data_max, value=(data_min, data_max)
    )

df_filtrado = df[
    df["location"].isin(paises_filtro)
    & (df["date"].dt.date >= periodo[0])
    & (df["date"].dt.date <= periodo[1])
]

if df_filtrado.empty:
    st.warning("Nenhum dado para os filtros selecionados.")
    st.stop()

ultima_data = df_filtrado["date"].max()
df_ultima_data = df_filtrado[df_filtrado["date"] == ultima_data]

st.subheader("📌 Indicadores Gerais")
col1, col2, col3 = st.columns(3)
col1.metric("Total de Casos", f"{int(df_ultima_data['total_cases'].sum()):,}")
col2.metric("Total de Óbitos", f"{int(df_ultima_data['total_deaths'].sum()):,}")
col3.metric("Países Analisados", df_filtrado["location"].nunique())

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs(
    [
        "📈 Casos ao longo do tempo",
        "☠️ Óbitos por país",
        "💉 Vacinação",
        "🔬 População vs Casos",
        "🗂️ Dados Brutos",
        "🧮 Query SQL",
    ]
)

with tab1:
    fig = px.line(
        df_filtrado, x="date", y="new_cases", color="location",
        title="Evolução de novos casos por país",
        labels={"date": "Data", "new_cases": "Novos Casos", "location": "País"},
    )
    st.plotly_chart(fig, use_container_width=True)

with tab2:
    fig = px.bar(
        df_ultima_data.sort_values("total_deaths", ascending=False),
        x="location", y="total_deaths",
        title=f"Total de óbitos por país (em {ultima_data.date()})",
        labels={"location": "País", "total_deaths": "Total de Óbitos"},
    )
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    df_vac = df_ultima_data.dropna(subset=["people_vaccinated"])
    if df_vac.empty:
        st.warning("Sem dados de vacinação disponíveis para a data mais recente selecionada.")
    else:
        fig = px.pie(
            df_vac, names="location", values="people_vaccinated",
            title=f"Proporção de pessoas vacinadas (1 dose) por país (em {ultima_data.date()})",
        )
        st.plotly_chart(fig, use_container_width=True)

with tab4:
    fig = px.scatter(
        df_ultima_data, x="population", y="total_cases", color="location", size="total_cases",
        title="Relação entre população e total de casos",
        labels={"population": "População", "total_cases": "Total de Casos", "location": "País"},
    )
    st.plotly_chart(fig, use_container_width=True)

with tab5:
    st.dataframe(df_filtrado, use_container_width=True)
    csv = df_filtrado.to_csv(index=False).encode("utf-8")
    st.download_button("⬇️ Baixar CSV", data=csv, file_name="covid_dados_filtrados.csv", mime="text/csv")

with tab6:
    st.write("Digite uma consulta SQL para executar diretamente no Snowflake.")
    query = st.text_area("Consulta SQL", value=f"SELECT * FROM {TABLE_NAME} LIMIT 10")
    if st.button("▶️ Executar Query"):
        try:
            session = get_session()
            resultado = session.sql(query).to_pandas()
            session.close()
            st.dataframe(resultado, use_container_width=True)
        except Exception as e:
            st.error(f"Erro ao executar query: {e}")
