
import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import calendar
from typing import Dict, Literal, Optional

# --- Helper Functions (Copied from Notebook) ---

volumes = {
    "OIL": 0.1589873,  # 1 bbl = 0.1589873 m3
    "GAS": 0.0283168,  # 1 scf = 0.0283168 m3
    "WATER": 0.1589873,  # conversion to have the equivalent in barrels
}

def clean_data(data_path: str) -> pd.DataFrame:
    df = pd.read_csv(data_path)

    # Format column names to SCREAMING_SNAKE_CASE
    df.columns = df.columns.str.replace(" ", "_")
    df.columns = df.columns.str.upper()

    # To avoid confusion in case of a csv file
    df = df.replace(",", "", regex=True)

    # Assuming the first row is already dropped if coming from the original Volve data
    # If loading directly from the original excel, you might need df = df.drop(index=[0]).reset_index(drop=True)

    df = df.fillna(0)

    # Convert necessary columns to int and float
    df[["NPDCODE", "YEAR",]] = df[["NPDCODE", "YEAR",]].astype(int)

    if df['MONTH'].dtype == 'object':
        df['MONTH'] = df['MONTH'].str[:3].str.title()
    else:
        abbr= dict(enumerate(calendar.month_abbr))
        abbr.pop(0)
        df['MONTH']=df['MONTH'].map(abbr)


    df[["ON_STREAM", "OIL", "GAS", "WATER", "WI", "GI"]] = df[["ON_STREAM", "OIL", "GAS", "WATER", "WI", "GI"]].astype(float)

    #Convert months to month abbreviations, 1 -> Jan, 2 -> Feb, ...etc
    abbr = dict(enumerate(calendar.month_abbr))
    abbr.pop(0)
    df["MONTH"] = df["MONTH"].map(abbr)
    df["MONTH"] = pd.Categorical(df["MONTH"], categories=list(abbr.values()), ordered=True)

    df = df.sort_values(["YEAR", "MONTH"]).reset_index(drop=True)

    return df


def annual_data(data: pd.DataFrame, well_name: Optional[str] = None, category: Optional[Literal["production", "injection"]] = None) -> pd.DataFrame:
    if well_name:
        return get_well_annual_data(data, well_name, category)
    else:
        return get_annual_data(data, category)


def monthly_data(data: pd.DataFrame, well_name: Optional[str] = None, parameter: Optional[Literal["ON_STREAM", "OIL", "GAS", "WATER", "GI", "WI"]] = None) -> pd.DataFrame:
    if well_name:
        return get_well_monthly_data(data, well_name, parameter)
    else:
        return get_monthly_data(data, parameter)


def generate_annual_dataframes(data: pd.DataFrame, well_name: Optional[str] = None) -> Dict[str, pd.DataFrame]:
    dataframes_collection = {}
    dataframes_collection["PRODUCTION"] = annual_data(data, well_name, category="production")
    dataframes_collection["INJECTION"] = annual_data(data, well_name, category="injection")
    return dataframes_collection


def generate_monthly_dataframes(data: pd.DataFrame, well_name: Optional[str] = None) -> Dict[str, pd.DataFrame]:
    dataframes_collection = {}
    parameters = ["ON_STREAM", "OIL", "GAS", "WATER", "GI", "WI"]
    for parameter in parameters:
        dataframes_collection[parameter] = monthly_data(data, well_name, parameter)
    return dataframes_collection


def generate_wellbores_dataframes(data: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    dataframes_collection = {}
    categories = ["PRODUCTION", "INJECTION", "HYBRID"]
    for category in categories:
        dataframes_collection[category] = wellbores_data(data, category)
    return dataframes_collection


def get_annual_data(data: pd.DataFrame, category: Optional[Literal["production", "injection"]] = None) -> pd.DataFrame:
    df = data.groupby("YEAR", as_index=False)[["ON_STREAM", "OIL", "GAS", "WATER", "WI", "GI"]].sum()
    if not category:
        return df
    category = category.strip().lower()
    if category in ["production", "prod"]:
        df["CUM_OIL"] = df["OIL"].cumsum()
        df["CUM_GAS"] = df["GAS"].cumsum()
        df["CUM_WATER"] = df["WATER"].cumsum()
        df = df.drop(columns=["ON_STREAM", "GI", "WI"])
    elif category in ["injection", "inj"]:
        df = df[["YEAR", "GI", "WI"]]
    return df

def get_monthly_data(
    data: pd.DataFrame,
    parameter: Optional[Literal["ON_STREAM", "OIL", "GAS", "WATER", "GI", "WI"]] = None
) -> pd.DataFrame:

    df = data.copy()

    # 🔥 مهم: حول MONTH لنص عادي قبل pivot
    df["MONTH"] = df["MONTH"].astype(str)

    df = df.groupby(["YEAR", "MONTH"], as_index=False)[
        ["ON_STREAM", "OIL", "GAS", "WATER", "GI", "WI"]
    ].sum()

    if not parameter:
        return df

    parameter = parameter.strip().upper().replace(" ", "_")

    df = df.pivot_table(
        values=parameter,
        index="MONTH",
        columns="YEAR",
        aggfunc="sum",
        fill_value=0
    )

    # 🔥 ترتيب الشهور بعد الـ pivot
    month_order = list(calendar.month_abbr)[1:]
    df = df.reindex(month_order)

    return df

def get_well_data(data: pd.DataFrame, well_name: str) -> pd.DataFrame:
    well_name = well_name.strip().upper()
    df = data.query("`WELLBORE_NAME` == @well_name").reset_index(drop=True)
    return df

def get_well_annual_data(
    data: pd.DataFrame,
    well_name: str,
    category: Optional[Literal["production", "injection"]] = None
) -> pd.DataFrame:
    df = get_well_data(data=data, well_name=well_name)
    df = df.groupby("YEAR", as_index=False)[["ON_STREAM", "OIL", "GAS", "WATER", "GI", "WI"]].sum()
    if not category:
        return df
    category = category.strip().lower()
    if category in ["production", "prod"]:
        df["CUM_OIL"] = df["OIL"].cumsum()
        df["CUM_GAS"] = df["GAS"].cumsum()
        df["CUM_WATER"] = df["WATER"].cumsum()
        df = df.drop(columns=["ON_STREAM", "GI", "WI"])
    elif category in ["injection", "inj"]:
        df = df[["YEAR", "GI", "WI"]]
    return df

def get_well_monthly_data(
    data: pd.DataFrame,
    well_name: str,
    parameter: Optional[Literal["ON_STREAM", "OIL", "GAS", "WATER", "GI", "WI"]] = None
) -> pd.DataFrame:

    df = get_well_data(data=data, well_name=well_name)

    df["MONTH"] = df["MONTH"].astype(str)

    if not parameter:
        return df

    parameter = parameter.strip().upper().replace(" ", "_")

    df = df.pivot_table(
        values=parameter,
        index="MONTH",
        columns="YEAR",
        aggfunc="sum",
        fill_value=0
    )

    month_order = list(calendar.month_abbr)[1:]
    df = df.reindex(month_order)

    return df

def determine_well_type(data: pd.DataFrame, well_name: str) -> str:
    well_df = get_well_data(data, well_name)
    if sum(well_df["OIL"] + well_df["GAS"]) > 0:
        if sum(well_df["GI"] + well_df["WI"]) > 0:
            return "HYBRID"
        else:
            return "PRODUCTION"
    else:
        return "INJECTION"

def wellbores_data(data: pd.DataFrame, category: Optional[Literal["production", "injection", "hybrid"]] = None) -> pd.DataFrame:
    df = data.groupby("WELLBORE_NAME", as_index=False)[["ON_STREAM", "OIL", "GAS", "WATER", "WI", "GI"]].sum()
    if not category:
        return df
    category = category.strip().lower()
    if category in ["production", "prod"]:
        df = df.query("OIL > 0 or GAS > 0")
    elif category in ["injection", "inj"]:
        df = df.query("GI > 0 or WI > 0")
    elif category in ["hybrid", "hb"]:
        df = df.query("(OIL > 0 or GAS > 0) and (GI > 0 or WI > 0)")
    df = df.reset_index(drop=True)
    return df

def analyze_production_wellbore(data: pd.DataFrame, well_name: str) -> go.Figure:
    fig = make_subplots(
        rows=2,
        cols=2,
        vertical_spacing=0.175,
        subplot_titles=(
            "<b>Annual Oil Production (m<sup>3</sup>)</b>", "<b>Monthly Oil Production (m<sup>3</sup>)</b>",
            "<b>Annual Gas Production (m<sup>3</sup>)</b>", "<b>Monthly Gas Production (m<sup>3</sup>)</b>"
        )
    )

    annual_df = annual_data(data, well_name)
    monthly_oil_df, monthly_gas_df = (generate_monthly_dataframes(data, well_name).get(key) for key in ("OIL", "GAS"))

    trace1 = go.Bar(
        x=annual_df["YEAR"],
        y=annual_df["OIL"],
        customdata=(annual_df["OIL"] / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="mediumspringgreen", line=dict(color="whitesmoke", width=1.2)),
        showlegend=False,
        name=""
    )

    trace2 = go.Heatmap(
        x=monthly_oil_df.columns,
        y=monthly_oil_df.index,
        z=monthly_oil_df.values,
        customdata=(monthly_oil_df.values / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="#F2FBF0", font_color="#333"),
        colorscale="Greens",
        showscale=False,
        name=""
    )

    trace3 = go.Bar(
        x=annual_df["YEAR"],
        y=annual_df["GAS"],
        customdata=(annual_df["GAS"] / volumes.get("GAS")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="crimson", line=dict(color="whitesmoke", width=1.2)),
        showlegend=False,
        name=""
    )
    trace4 = go.Heatmap(
        x=monthly_gas_df.columns,
        y=monthly_gas_df.index,
        z=monthly_gas_df.values,
        customdata=(monthly_gas_df.values / volumes.get("GAS")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="#FEF5F1", font_color="#333"),
        colorscale="Reds",
        showscale=False,
        name=""
    )

    data_traces = [trace1, trace2, trace3, trace4]
    i = 0

    for row in range(1, 3):
        for col in range(1, 3):
            fig.add_trace(data_traces[i], row=row, col=col)
            i += 1
            fig.update_xaxes(title_text="Year", tickmode="array", tickvals=annual_df["YEAR"], row=row, col=col)

    fig.update_yaxes(title_text="Oil Volume", row=1, col=1)
    fig.update_yaxes(title_text="Month", autorange="reversed", row=1, col=2)
    fig.update_yaxes(title_text="Gas Volume", row=2, col=1)
    fig.update_yaxes(title_text="Month", autorange="reversed", row=2, col=2)

    for anno in fig.layout.annotations:
        anno.font.size = 14 # Smaller font size for subplots in dashboard

    fig.update_layout(
        title=dict(text=f"<b>Wellbore {well_name.upper()}</b>", font_size=16),
        height=700, # Adjusted height for dashboard
        font_size=12,
        margin=dict(t=80, b=50), # Adjusted margins
        template='plotly_dark'
    )

    return fig

def analyze_injection_wellbore(data: pd.DataFrame, well_name: str) -> go.Figure:
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            "<b>Annual Water Injection (m<sup>3</sup>)</b>",
            "<b>Monthly Water Injection (m<sup>3</sup>)</b>"
        )
    )

    annual_df = annual_data(data, well_name)
    monthly_water_injection_df = monthly_data(data, well_name, parameter="WI")

    trace1 = go.Bar(
        x=annual_df["YEAR"],
        y=annual_df["WI"],
        customdata=(annual_df["WI"] / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        hoverlabel=dict(bgcolor="aliceblue", font_color="#333"),
        marker=dict(color="deepskyblue", line=dict(color="whitesmoke", width=1.2)),
        name=""
    )

    trace2 = go.Heatmap(
        x=monthly_water_injection_df.columns,
        y=monthly_water_injection_df.index,
        z=monthly_water_injection_df.values,
        customdata=(monthly_water_injection_df.values / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="aliceblue", font_color="#333"),
        colorscale="Blues",
        showscale=False,
        name=""
    )

    fig.add_trace(trace1, row=1, col=1)
    fig.add_trace(trace2, row=1, col=2)

    for col in range(1, 3):
        fig.update_xaxes(title_text="Year", tickmode="array", tickvals=annual_df["YEAR"], row=1, col=col)

    fig.update_yaxes(title_text="Water Volume", row=1, col=1)
    fig.update_yaxes(title_text="Month", autorange="reversed", row=1, col=2)

    for anno in fig.layout.annotations:
        anno.font.size = 14

    fig.update_layout(
        title=dict(text=f"<b>Wellbore {well_name.upper()}</b>", font_size=16),
        height=400, # Adjusted height
        font_size=12,
        margin=dict(t=80, b=50),
        template='plotly_dark'
    )

    return fig

def analyze_hybrid_wellbore(data: pd.DataFrame, well_name: str) -> go.Figure:
    fig = make_subplots(
        rows=2,
        cols=3,
        vertical_spacing=0.185,
        subplot_titles=(
            "<b>Annual Oil Production (m<sup>3</sup>)</b>", "<b>Annual Gas Production (m<sup>3</sup>)</b>",
            "<b>Annual Water Injection (m<sup>3</sup>)</b>", "<b>Monthly Oil Production (m<sup>3</sup>)</b>",
            "<b>Monthly Gas Production (m<sup>3</sup>)</b>", "<b>Monthly Water Injection (m<sup>3</sup>)</b>"
        )
    )

    annual_df = annual_data(data, well_name)
    monthly_oil_df, monthly_gas_df, monthly_wi_df = (generate_monthly_dataframes(data, well_name).get(key) for key in ("OIL", "GAS", "WI"))

    trace1 = go.Bar(
        x=annual_df["YEAR"],
        y=annual_df["OIL"],
        customdata=(annual_df["OIL"] / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="mediumspringgreen", line=dict(color="whitesmoke", width=1.2)),
        showlegend=False,
        name=""
    )

    trace2 = go.Bar(
        x=annual_df["YEAR"],
        y=annual_df["GAS"],
        customdata=(annual_df["GAS"] / volumes.get("GAS")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="crimson", line=dict(color="whitesmoke", width=1.2)),
        showlegend=False,
        name=""
    )

    trace3 = go.Bar(
        x=annual_df["YEAR"],
        y=annual_df["WI"],
        customdata=(annual_df["WI"] / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="deepskyblue", line=dict(color="whitesmoke", width=1.2)),
        showlegend=False,
        name=""
    )

    trace4 = go.Heatmap(
        x=monthly_oil_df.columns,
        y=monthly_oil_df.index,
        z=monthly_oil_df.values,
        customdata=(monthly_oil_df.values / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="#F2FBF0", font_color="#333"),
        colorscale="Greens",
        showscale=False,
        name=""
    )

    trace5 = go.Heatmap(
        x=monthly_gas_df.columns,
        y=monthly_gas_df.index,
        z=monthly_gas_df.values,
        customdata=(monthly_gas_df.values / volumes.get("GAS")),
            hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="#FEF5F1", font_color="#333"),
        colorscale="Reds",
        showscale=False,
        name=""
    )

    trace6 = go.Heatmap(
        x=monthly_wi_df.columns,
        y=monthly_wi_df.index,
        z=monthly_wi_df.values,
        customdata=(monthly_wi_df.values / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="aliceblue", font_color="#333"),
        colorscale="Blues",
        showscale=False,
        name=""
    )

    data_traces = [trace1, trace2, trace3, trace4, trace5, trace6]
    i = 0

    for row in range(1, 3):
        for col in range(1, 4):
            fig.add_trace(data_traces[i], row=row, col=col)
            i += 1
            fig.update_xaxes(title_text="Year", tickmode="array", tickvals=annual_df["YEAR"], row=row, col=col)

    fig.update_yaxes(title_text="Oil Volume", row=1, col=1)
    fig.update_yaxes(title_text="Gas Volume", row=1, col=2)
    fig.update_yaxes(title_text="Water Volume", row=1, col=3)
    fig.update_yaxes(title_text="Month", autorange="reversed", row=2, col=1)
    fig.update_yaxes(title_text="Month", autorange="reversed", row=2, col=2)
    fig.update_yaxes(title_text="Month", autorange="reversed", row=2, col=3)

    for anno in fig.layout.annotations:
        anno.font.size = 14

    fig.update_layout(
        title=dict(text=f"<b>Wellbore {well_name.upper()}</b>", font_size=16),
        height=700, # Adjusted height
        font_size=12,
        margin=dict(t=80, b=50),
        template='plotly_dark'
    )

    return fig

def analyze_wellbore(data: pd.DataFrame, well_name: str) -> go.Figure:
    well_type = determine_well_type(data, well_name)
    if well_type == "PRODUCTION":
        return analyze_production_wellbore(data, well_name)
    elif well_type == "INJECTION":
        return analyze_injection_wellbore(data, well_name)
    else:
        return analyze_hybrid_wellbore(data, well_name)



# --- Streamlit App --- 

st.set_page_config(page_title="Volve Field Production Analysis", layout="wide")

st.title("Volve Field Production Analysis Dashboard")

# Data Loading
DATA_PATH = "volve_data.csv"
@st.cache_data
def load_data(data_path):
    data = pd.read_csv(data_path)
    # Re-apply cleaning steps here to ensure consistency with notebook
    df = clean_data(data_path)
    return df

volve_df = load_data(DATA_PATH)

# --- 1. Executive Summary Section (The Top Cards) ---
st.header("Executive Summary")

# Calculate Metrics
total_oil_volume = volve_df["OIL"].sum()
total_gas_volume = volve_df["GAS"].sum()
total_water_volume = volve_df["WATER"].sum()
unique_active_wellbores = volve_df["WELLBORE_NAME"].nunique()

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.metric(label="Total Oil Volume (m³)", value=f"{total_oil_volume:,.0f}")
with col2:
    st.metric(label="Total Gas Volume (m³)", value=f"{total_gas_volume:,.0f}")
with col3:
    st.metric(label="Total Water Volume (m³)", value=f"{total_water_volume:,.0f}")
with col4:
    st.metric(label="Unique Active Wellbores", value=f"{unique_active_wellbores}")

st.markdown("--- ---")


# --- 2. Systematic Analysis (Navigation Tabs) ---
st.header("Systematic Analysis")

tab1, tab2, tab3, tab4 = st.tabs(["Production Trends", "Well Performance", "Statistical Correlations", "Operational Anomalies"])

with tab1:
    st.subheader("Production Trends")

    # Annual production and injection dataframes
    annual_production_df, annual_injection_df = generate_annual_dataframes(volve_df).values()

    # Monthly production and injection dataframes
    monthly_oil_production_df = get_monthly_data(data=volve_df, parameter='OIL')
    monthly_gas_production_df = get_monthly_data(data=volve_df , parameter='GAS')
    monthly_water_injection_df = get_monthly_data(volve_df, parameter="WI")


    st.markdown("### Annual Hydrocarbon Production")
    fig_oil_annual = go.Figure()
    fig_oil_annual.add_trace(go.Scatter(
        x=annual_production_df["YEAR"],
        y=annual_production_df["OIL"],
        customdata=annual_production_df["OIL"] / volumes.get("OIL"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        line=dict(color="red", dash="dash", shape="spline", width=3),
        marker_size=10,
        name="Profile"
    ))
    fig_oil_annual.add_trace(go.Bar(
        x=annual_production_df["YEAR"],
        y=annual_production_df["OIL"],
        customdata=annual_production_df["OIL"] / volumes.get("OIL"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="lime", line=dict(color="white", width=1.2)),
        name="Distribution"
    ))
    fig_oil_annual.update_layout(
        title="<b>Annual Oil Production (m<sup>3</sup>)</b>",
        xaxis=dict(title="Year", tickmode="array", tickvals=annual_production_df["YEAR"]),
        yaxis=dict(title="Oil Volume", hoverformat=",.0f"),
        font_size=12,
        height=400, template='plotly_dark'
    )
    st.plotly_chart(fig_oil_annual, use_container_width=True)
    st.info("Technical Insight: The annual oil production shows a peak in 2009, followed by a decline, indicating initial reservoir depletion. A slight recovery is observed between 2014-2015, likely due to new drilling activities.")


    fig_gas_annual = go.Figure()
    fig_gas_annual.add_trace(go.Scatter(
        x=annual_production_df["YEAR"],
        y=annual_production_df["GAS"],
        customdata=annual_production_df["GAS"] / volumes.get("GAS"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        line=dict(color="darkcyan", dash="dash", shape="spline", width=3),
        marker_size=10,
        name="Profile"
    ))
    fig_gas_annual.add_trace(go.Bar(
        x=annual_production_df["YEAR"],
        y=annual_production_df["GAS"],
        customdata=annual_production_df["GAS"] / volumes.get("GAS"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="tomato", line=dict(color="white", width=1.2)),
        name="Distribution"
    ))
    fig_gas_annual.update_layout(
        title="<b>Annual Gas Production (m<sup>3</sup>)</b>",
        xaxis=dict(title="Year", tickmode="array", tickvals=annual_production_df["YEAR"]),
        yaxis=dict(title="Gas Volume", hoverformat=",.0f"),
        font_size=12,
        height=400, template='plotly_dark'
    )
    st.plotly_chart(fig_gas_annual, use_container_width=True)
    st.info("Technical Insight: Similar to oil, annual gas production also shows a peak in early years and a subsequent decline, influenced by reservoir dynamics and operational changes. The field's gas production ceased in 2016.")

    st.markdown("### Annual Liquid Production and Water Injection")
    fig_liquid_water = go.Figure()
    fig_liquid_water.add_trace(go.Scatter(
        x=annual_production_df["YEAR"],
        y=annual_production_df["OIL"],
        line=dict(color="lime", shape="spline", width=3),
        marker_size=10,
        name="Oil"
    ))
    fig_liquid_water.add_trace(go.Scatter(
        x=annual_production_df["YEAR"],
        y=annual_production_df["WATER"],
        line=dict(color="blue", shape="spline", width=3),
        marker_size=10,
        name="Water"
    ))
    fig_liquid_water.update_layout(
        title="<b>Annual Liquid Production (m<sup>3</sup>)</b>",
        xaxis=dict(title="Year", tickmode="array", tickvals=annual_production_df["YEAR"]),
        yaxis=dict(title="Liquid Volume", hoverformat=",.0f"),
        hovermode="x unified", font_size=12, height=400, template='plotly_dark'
    )
    st.plotly_chart(fig_liquid_water, use_container_width=True)
    st.info("Technical Insight: An inverse relationship is evident between oil and water production, indicating water breakthrough in later years. As oil production declines, water production significantly increases.")

    fig_inj_prod = go.Figure()
    fig_inj_prod.add_trace(go.Scatter(
        x=annual_production_df["YEAR"],
        y=annual_production_df["OIL"],
        customdata=annual_production_df["OIL"] / volumes.get("OIL"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        line=dict(color="#19CA9C", width=3, shape="spline"),
        marker_size=10,
        name="OIL"
    ))
    fig_inj_prod.add_trace(go.Scatter(
        x=annual_production_df["YEAR"],
        y=annual_production_df["WATER"],
        customdata=annual_production_df["WATER"] / volumes.get("WATER"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        line=dict(color="#636EFA", width=3, shape="spline"),
        marker_size=10,
        name="WATER"
    ))
    fig_inj_prod.add_trace(go.Scatter(
        x=annual_injection_df["YEAR"],
        y=annual_injection_df["WI"],
        customdata=annual_injection_df["WI"] / volumes.get("WATER"),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        line=dict(color="#AB63FA", width=3, shape="spline"),
        marker_size=10,
        name="Water Injection"
    ))
    fig_inj_prod.update_layout(
        title="<b>Liquid Production Vs. Water Injection (m<sup>3</sup>)</b>",
        legend=dict(orientation="h", x=0.35, y=-0.15),
        xaxis=dict(title="Year", tickmode="array", tickvals=annual_production_df["YEAR"]),
        yaxis=dict(title="Liquid Volume", hoverformat=",.0f"),
        font_size=12, height=450, template='plotly_dark'
    )
    st.plotly_chart(fig_inj_prod, use_container_width=True)
    st.info("Technical Insight: Water injection started in 2008. The rise in water production from 2010 onwards, despite increased water injection, suggests the injected water is breaking through to production wells, indicating a need for improved sweep efficiency.")

    st.markdown("### Monthly Production Heatmaps")
    fig_monthly_oil = go.Figure(data=go.Heatmap(
        x=monthly_oil_production_df.columns,
        y=monthly_oil_production_df.index,
        z=monthly_oil_production_df.values,
        customdata=(monthly_oil_production_df.values / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="#F2FBF0", font_color="#333"),
        colorscale="Greens", name=""
    ))
    fig_monthly_oil.update_layout(
        title="<b>Monthly Oil Production (m<sup>3</sup>)</b>",
        xaxis=dict(title="Year", tickmode="array", tickvals=monthly_oil_production_df.columns),
        yaxis=dict(title="Month", autorange="reversed"),
        font_size=12, height=400, template='plotly_dark'
    )
    st.plotly_chart(fig_monthly_oil, use_container_width=True)
    st.info("Technical Insight: The monthly oil production heatmap clearly visualizes periods of high and low output, highlighting the cyclical nature or specific operational events affecting production throughout the field's lifespan.")

    fig_monthly_gas = go.Figure(data=go.Heatmap(
        x=monthly_gas_production_df.columns,
        y=monthly_gas_production_df.index,
        z=monthly_gas_production_df.values,
        customdata=(monthly_gas_production_df.values / volumes.get("GAS")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="#FEF5F1", font_color="#333"),
        colorscale="Reds", name=""
    ))
    fig_monthly_gas.update_layout(
        title="<b>Monthly Gas Production (m<sup>3</sup>)</b>",
        xaxis=dict(title="Year", tickmode="array", tickvals=monthly_gas_production_df.columns),
        yaxis=dict(title="Month", autorange="reversed"),
        font_size=12, height=400, template='plotly_dark'
    )
    st.plotly_chart(fig_monthly_gas, use_container_width=True)
    st.info("Technical Insight: Monthly gas production mirrors the oil production trends, showing consistent patterns of decline and the impact of operational interruptions. This indicates a strong correlation between oil and gas production from the reservoir.")

    fig_monthly_wi = go.Figure(data=go.Heatmap(
        x=monthly_water_injection_df.columns,
        y=monthly_water_injection_df.index,
        z=monthly_water_injection_df.values,
        customdata=(monthly_water_injection_df.values / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        hoverlabel=dict(bgcolor="aliceblue", font_color="#333"),
        colorscale="Blues", name=""
    ))
    fig_monthly_wi.update_layout(
        title="<b>Monthly Water Injection (m<sup>3</sup>)</b>",
        xaxis=dict(title="Year", tickmode="array", tickvals=monthly_water_injection_df.columns),
        yaxis=dict(title="Month", autorange="reversed"),
        font_size=12, height=400, template='plotly_dark'
    )
    st.plotly_chart(fig_monthly_wi, use_container_width=True)
    st.info("Technical Insight: The water injection heatmap reveals the scheduling and intensity of injection efforts throughout the field's life, highlighting strategic periods of increased injection to support reservoir pressure and production.")


with tab2:
    st.subheader("Well Performance")

    production_wells_df, injection_wells_df, hybrid_wells_df = (generate_wellbores_dataframes(volve_df).get(key) for key in ("PRODUCTION", "INJECTION", "HYBRID"))

    st.markdown("### Fluid Production per Wellbore")
    fig_well_prod = go.Figure()
    fig_well_prod.add_trace(go.Bar(
        x=production_wells_df["WELLBORE_NAME"],
        y=production_wells_df["OIL"],
        customdata=(production_wells_df["OIL"] / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="#19CA9C", line=dict(color="whitesmoke", width=1.2)),
        offsetgroup=1,
        name="OIL"
    ))
    fig_well_prod.add_trace(go.Bar(
        x=production_wells_df["WELLBORE_NAME"],
        y=production_wells_df["GAS"],
        customdata=(production_wells_df["GAS"] / volumes.get("GAS")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="#EE553C", line=dict(color="whitesmoke", width=1.2)),
        offsetgroup=2,
        name="GAS"
    ))
    fig_well_prod.add_trace(go.Bar(
        x=production_wells_df["WELLBORE_NAME"],
        y=production_wells_df["WATER"],
        customdata=(production_wells_df["WATER"] / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        marker=dict(color="#636EFA", line=dict(color="whitesmoke", width=1.2)),
        offsetgroup=3,
        name="WATER"
    ))
    fig_well_prod.update_layout(
        title="<b>Fluid Production per Wellbore (m<sup>3</sup>)</b>",
        xaxis_title="Wellbore name",
        yaxis=dict(title="Volume", hoverformat=",.0f"),
        legend=dict(orientation="h", x=0.35, y=1.1),
        font_size=12, height=450, barmode='group', template='plotly_dark'
    )
    st.plotly_chart(fig_well_prod, use_container_width=True)
    st.info("Technical Insight: This chart highlights significant variations in hydrocarbon and water production across different wellbores. Well 15/9-F-12 is the highest producer, while 15/9-F-14 shows notably high water production, indicating potential water management issues.")

    st.markdown("### Water Injection per Wellbore")
    fig_well_inj = go.Figure(data=go.Bar(
        x=injection_wells_df["WELLBORE_NAME"],
        y=injection_wells_df["WI"],
        customdata=(injection_wells_df["WI"] / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{y:,.0f}"]),
        hoverlabel=dict(bgcolor="aliceblue", font_color="#333"),
        marker=dict(color=injection_wells_df["WI"], colorscale="Blues", line=dict(color="gray", width=1.2)),
        name=""
    ))
    fig_well_inj.update_layout(
        title="<b>Water Injection per Wellbore (m<sup>3</sup>)</b>",
        xaxis_title="Wellbore name",
        yaxis=dict(title="Water Volume", hoverformat=",.0f"),
        font_size=12, height=450, template='plotly_dark'
    )
    st.plotly_chart(fig_well_inj, use_container_width=True)
    st.info("Technical Insight: The distribution of water injection volumes across injection wellbores reveals the primary wells responsible for maintaining reservoir pressure. Well 15/9-F-4 is the highest water injector.")

    st.markdown("### Individual Wellbore Analysis")
    selected_wellbore = st.selectbox(
        "Select a wellbore for detailed analysis:",
        volve_df["WELLBORE_NAME"].unique()
    )

    if selected_wellbore:
        wellbore_analysis_fig = analyze_wellbore(volve_df, selected_wellbore)
        st.plotly_chart(wellbore_analysis_fig, use_container_width=True)
        st.info(f"Technical Insight: Detailed analysis for {selected_wellbore} reveals its specific production/injection profile, including annual and monthly trends for different fluids. This granular view helps identify individual well performance issues or successes. For example, Well 15/9-F-5 transitioned from injection to production in its later years.")


with tab3:
    st.subheader("Statistical Correlations")

    st.markdown("### Correlation Matrix (Production and Injection Volumes)")
    correlation_df = volve_df[["OIL", "GAS", "WATER", "GI", "WI"]].corr()
    fig_corr = go.Figure(data=go.Heatmap(
        z=correlation_df.values,
        x=correlation_df.columns,
        y=correlation_df.columns,
        colorscale='Viridis',
        colorbar=dict(title="Correlation"),
        hovertemplate='Variable X: %{x}<br>Variable Y: %{y}<br>Correlation: %{z:.2f}<extra></extra>'
    ))
    fig_corr.update_layout(
        title="<b>Correlation Matrix of Fluid Volumes</b>",
        font_size=12, height=500, template='plotly_dark'
    )
    st.plotly_chart(fig_corr, use_container_width=True)
    st.info("Technical Insight: The correlation matrix visually represents the relationships between different fluid volumes. Strong positive correlations between oil and gas production are expected, while correlations between production and injection fluids can indicate reservoir connectivity and sweep efficiency.")

    st.markdown("### Oil Production vs. Water Production")
    fig_scatter = go.Figure(data=go.Scatter(
        x=volve_df["WATER"],
        y=volve_df["OIL"],
        mode='markers',
        marker=dict(
            size=8,
            color=volve_df["YEAR"],
            colorscale='Plasma',
            colorbar=dict(title='Year'),
            showscale=True
        ),
        hovertemplate='Water Production (m³): %{x:,.0f}<br>Oil Production (m³): %{y:,.0f}<br>Year: %{marker.color}<extra></extra>'
    ))
    fig_scatter.update_layout(
        title="<b>Monthly Oil Production vs. Water Production (Colored by Year)</b>",
        xaxis_title="Water Production (m³)",
        yaxis_title="Oil Production (m³)",
        font_size=12, height=500, template='plotly_dark'
    )
    st.plotly_chart(fig_scatter, use_container_width=True)
    st.info("Technical Insight: This scatter plot illustrates the inverse relationship between oil and water production over time. The color coding by year helps to visualize the progression of water cut and the impact on oil production as the field matures.")

with tab4:
    st.subheader("Operational Anomalies")

    st.markdown("### Impact of 2012 Shutdown on Monthly Production")

    # Filter data for 2012-2013 to highlight the anomaly
    df_2012_2013 = volve_df[volve_df['YEAR'].isin([2011, 2012, 2013])].copy()
    monthly_oil_2012 = get_monthly_data(df_2012_2013, parameter='OIL')
    monthly_gas_2012 = get_monthly_data(df_2012_2013, parameter='GAS')
    monthly_wi_2012 = get_monthly_data(df_2012_2013, parameter='WI')

    fig_anomaly = make_subplots(rows=3, cols=1,
                                 subplot_titles=(
                                     "<b>Monthly Oil Production (2011-2013)</b>",
                                     "<b>Monthly Gas Production (2011-2013)</b>",
                                     "<b>Monthly Water Injection (2011-2013)</b>"
                                 ),
                                 vertical_spacing=0.15
                                )

    fig_anomaly.add_trace(go.Heatmap(
        x=monthly_oil_2012.columns,
        y=monthly_oil_2012.index,
        z=monthly_oil_2012.values,
        customdata=(monthly_oil_2012.values / volumes.get("OIL")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        colorscale="Greens", showscale=False
    ), row=1, col=1)

    fig_anomaly.add_trace(go.Heatmap(
        x=monthly_gas_2012.columns,
        y=monthly_gas_2012.index,
        z=monthly_gas_2012.values,
        customdata=(monthly_gas_2012.values / volumes.get("GAS")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>SCF:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        colorscale="Reds", showscale=False
    ), row=2, col=1)

    fig_anomaly.add_trace(go.Heatmap(
        x=monthly_wi_2012.columns,
        y=monthly_wi_2012.index,
        z=monthly_wi_2012.values,
        customdata=(monthly_wi_2012.values / volumes.get("WATER")),
        hovertemplate="<br>".join(["<b>%{y} %{x}</b><br>", "<b>barrels:</b> %{customdata:,.0f}", "<b>cubic meters:</b> %{z:,.0f}"]),
        colorscale="Blues", showscale=False
    ), row=3, col=1)

    fig_anomaly.update_layout(
        title="", # Subplots titles are sufficient
        height=900, font_size=12, template='plotly_dark',
        margin=dict(t=80, b=50)
    )
    fig_anomaly.update_yaxes(autorange="reversed")
    fig_anomaly.update_xaxes(title_text="Year", tickmode="array", tickvals=monthly_oil_2012.columns)

    st.plotly_chart(fig_anomaly, use_container_width=True)
    st.info("Technical Insight: The heatmaps vividly show a significant drop in oil, gas production, and water injection during August-September 2012. This anomaly is consistent with the reported temporary field shutdown due to anchor line problems, highlighting the impact of operational disruptions on overall field performance.")



# --- 4. Strategic Synthesis ---
st.header("Conclusion and Strategic Recommendations")

st.markdown("The Volve field exhibited a typical lifecycle characterized by an initial production peak, followed by a decline influenced by water breakthrough. Strategic interventions, such as new drilling programs, successfully extended its economic life. The analysis underscores the critical importance of effective water management and timely operational adjustments for maximizing field recovery and profitability.")

st.markdown("### Strategic Recommendations:")
st.markdown(
    """
    -   **Optimize Water Management:** Implement advanced water shut-off technologies and consider enhanced oil recovery (EOR) methods for wellbores exhibiting high water cut to improve the oil-water ratio and reduce processing costs.
    -   **Continuous Performance Monitoring:** Establish a robust system for continuous monitoring of individual wellbore performance, particularly for hybrid wells, to dynamically adjust their operational roles (production vs. injection) based on real-time reservoir conditions and economic viability.
    -   **Robust Contingency Planning:** Develop comprehensive contingency plans for critical infrastructure components to minimize production deferment during unexpected shutdowns. This proactive approach will reduce the financial impact of operational disruptions.
    """
)
