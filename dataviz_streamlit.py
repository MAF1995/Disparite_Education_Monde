import os
import io
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components
import numpy as np


def _read_secret(name: str) -> str:
    try:
        value = st.secrets.get(name, "")
    except Exception:
        value = ""
    return str(value).strip()


def _read_secret_or_env(name: str, default: str = "") -> str:
    secret_val = _read_secret(name)
    if secret_val:
        return secret_val
    return os.getenv(name, default).strip()


PROMETHEUS_URL = _read_secret_or_env("PROMETHEUS_URL", "http://localhost:9090")
DEFAULT_STEP = "15s"
WORLD_BANK_API = "https://api.worldbank.org/v2"
PAYPAL_QR_CANDIDATES = [Path("Prez/qrcode.png"), Path("prez/qrcode.png")]
PROFILE_PHOTO_CANDIDATES = [
    Path("Prez/FALIGANT Marc-Alfred-311.JPG"),
    Path("prez/FALIGANT Marc-Alfred-311.JPG"),
    Path("Prez/profile.jpg"),
    Path("prez/profile.jpg"),
]
CREATOR_NAME = "Marc-Alfred FALIGANT"
CREATOR_ROLE = "Data Engineer"
CREATOR_LINKEDIN = "https://www.linkedin.com/in/mafaligant/"

CSV_1 = Path("data/1- Share of population with no formal education.csv")
CSV_2 = Path("data/2- learning-adjusted-years-of-school-lays.csv")
CSV_3 = Path("data/3- number-of-out-of-school-children.csv")
CSV_4 = Path("data/4- gender-gap-education-levels.csv")
COUNTRY_EVENTS_CSV = Path("data/country_events.csv")

PALETTE = {
    "green": "#3F7C5A",
    "green_dark": "#2E5D43",
    "beige": "#DCC9A7",
    "cream": "#FAF6EE",
    "brown": "#6E4B3A",
    "blue_male": "#4C78A8",
    "pink_female": "#E07BAA",
}

THEME_CSS = f"""
<style>
:root {{
  --green: {PALETTE["green"]};
  --green-dark: {PALETTE["green_dark"]};
  --beige: {PALETTE["beige"]};
  --cream: {PALETTE["cream"]};
  --brown: {PALETTE["brown"]};
}}
.stApp {{
  background: linear-gradient(180deg, var(--cream) 0%, #f3ece0 100%);
}}
h1, h2, h3 {{
  color: var(--green-dark);
}}
[data-testid="stMetricValue"] {{
  color: var(--brown);
}}
.helper-box {{
  background: linear-gradient(135deg, #f7f1e5 0%, #efe4d1 100%);
  border: 1px solid #dbc8a8;
  padding: 0.8rem 1rem;
  border-radius: 12px;
  color: #5d4637;
}}
.credit-box {{
  background: linear-gradient(135deg, #f7f1e5 0%, #efe4d1 100%);
  border: 1px solid #dbc8a8;
  padding: 0.6rem 0.8rem;
  border-radius: 12px;
  color: #5d4637;
}}
</style>
"""

GENDER_METRICS = {
    "Supérieur (tertiary)": (
        "Combined gross enrolment ratio for tertiary education, female",
        "Combined gross enrolment ratio for tertiary education, male",
    ),
    "Secondaire": (
        "Combined total net enrolment rate, secondary, female",
        "Combined total net enrolment rate, secondary, male",
    ),
    "Primaire": (
        "Combined total net enrolment rate, primary, female",
        "Combined total net enrolment rate, primary, male",
    ),
}

INDICATOR_LABELS = {
    "no_formal_education_pct": "Part sans éducation formelle (%)",
    "some_formal_education_pct": "Part avec éducation formelle (%)",
    "learning_adjusted_years": "Années d'école ajustées",
    "out_of_school_male": "Garçons hors école (volume)",
    "out_of_school_female": "Filles hors école (volume)",
    "tertiary_female": "Inscription supérieur - Femmes",
    "tertiary_male": "Inscription supérieur - Hommes",
    "secondary_female": "Inscription secondaire - Femmes",
    "secondary_male": "Inscription secondaire - Hommes",
    "primary_female": "Inscription primaire - Femmes",
    "primary_male": "Inscription primaire - Hommes",
}

EVENT_TYPE_COLORS = {
    "law": "#3F7C5A",
    "war": "#B02A37",
    "policy": "#A66E2E",
    "political": "#6E4B3A",
    "economic": "#9467BD",
    "environmental": "#2A9D8F",
    "other": "#8D7A6B",
}


def inject_theme() -> None:
    st.markdown(THEME_CSS, unsafe_allow_html=True)


def get_profile_photo_path() -> Optional[Path]:
    return next((p for p in PROFILE_PHOTO_CANDIDATES if p.exists()), None)


def render_creator_identity(position: str = "header") -> None:
    box_title = "Crédentials" if position == "header" else "Crédentials"
    photo = get_profile_photo_path()
    c1, c2, c3 = st.columns([0.9, 4.0, 1.3])
    with c1:
        if photo is not None:
            st.image(str(photo), width=70)
    with c2:
        st.markdown(
            f"""
<div class="credit-box">
<b>{box_title}</b><br>
{CREATOR_NAME} - {CREATOR_ROLE}<br>
Profil LinkedIn: <a href="{CREATOR_LINKEDIN}" target="_blank">{CREATOR_LINKEDIN}</a>
</div>
""",
            unsafe_allow_html=True,
        )
    with c3:
        with st.popover("Consulter le profil du créateur"):
            st.link_button("Ouvrir LinkedIn", CREATOR_LINKEDIN, use_container_width=True)


def get_monitoring_admin_password() -> str:
    return _read_secret_or_env("MONITORING_ADMIN_PASSWORD", "")


def is_monitoring_admin() -> bool:
    return bool(st.session_state.get("is_monitoring_admin", False))


def render_monitoring_admin_login() -> bool:
    admin_password = get_monitoring_admin_password()
    with st.sidebar:
        st.caption("Mode d'accès")
        if not admin_password:
            st.info("Mode visiteur : l'onglet monitoring est masqué.")
            return False

        st.markdown("### Accès administrateur")
        entered = st.text_input("Mot de passe admin", type="password", key="monitoring_admin_pwd")
        c_login, c_logout = st.columns(2)
        with c_login:
            login_clicked = st.button("Se connecter", use_container_width=True, key="monitoring_login_btn")
        with c_logout:
            logout_clicked = st.button("Se déconnecter", use_container_width=True, key="monitoring_logout_btn")

        if logout_clicked:
            st.session_state["is_monitoring_admin"] = False
        if login_clicked:
            st.session_state["is_monitoring_admin"] = entered == admin_password
            if not st.session_state["is_monitoring_admin"]:
                st.error("Mot de passe incorrect.")
        if is_monitoring_admin():
            st.success("Accès admin actif.")
        else:
            st.caption("Monitoring réservé à l'admin.")
    return is_monitoring_admin()


def inject_map_autoplay_script(years: List[int], speed_ms: int = 333) -> None:
    if not years:
        return
    safe_years = [int(y) for y in sorted(set(years))]
    frame_names_js = "[" + ",".join([f"'{y}'" for y in safe_years]) + "]"
    cycle_ms = max(1200, (speed_ms + 120) * len(safe_years) + 450)
    components.html(
        f"""
<script>
(function() {{
  const ROOT = window.parent;
  const KEY = "__edu_timeline_autoplay__";
  const FRAME_NAMES = {frame_names_js};
  const SPEED = {int(speed_ms)};
  const TRANS = 120;
  const CYCLE = {int(cycle_ms)};
  const run = () => {{
    const Plotly = ROOT.Plotly || window.Plotly;
    const charts = ROOT.document.querySelectorAll('div[data-testid="stPlotlyChart"] .js-plotly-plot');
    if (!Plotly || !charts || charts.length === 0) return false;
    const gd = charts[0];
    Plotly.animate(gd, FRAME_NAMES, {{
      frame: {{duration: SPEED, redraw: true}},
      transition: {{duration: TRANS}},
      mode: "immediate",
      fromcurrent: true
    }});
    return true;
  }};
  const bootstrap = () => {{
    if (!run()) return false;
    if (ROOT[KEY] && ROOT[KEY].intervalId) {{
      clearInterval(ROOT[KEY].intervalId);
    }}
    ROOT[KEY] = {{
      intervalId: setInterval(() => run(), CYCLE)
    }};
    return true;
  }};
  let attempts = 0;
  const timer = setInterval(() => {{
    attempts += 1;
    if (bootstrap() || attempts > 25) {{
      clearInterval(timer);
    }}
  }}, 250);
}})();
</script>
""",
        height=0,
    )


def scale_series(values: pd.Series, min_out: float, max_out: float, clip_min: float = 0.0) -> pd.Series:
    series = pd.to_numeric(values, errors="coerce").fillna(0.0)
    series = series.clip(lower=clip_min)
    vmin = float(series.min())
    vmax = float(series.max())
    if vmax == vmin:
        return pd.Series([((min_out + max_out) / 2.0)] * len(series), index=series.index)
    return min_out + (series - vmin) * (max_out - min_out) / (vmax - vmin)


def prom_query(query: str) -> List[Dict]:
    response = requests.get(
        f"{PROMETHEUS_URL}/api/v1/query",
        params={"query": query},
        timeout=20,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "success":
        raise RuntimeError(f"Prometheus query failed: {payload}")
    return payload["data"]["result"]


def prom_query_range(query: str, start: datetime, end: datetime, step: str = DEFAULT_STEP) -> List[Dict]:
    response = requests.get(
        f"{PROMETHEUS_URL}/api/v1/query_range",
        params={
            "query": query,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "step": step,
        },
        timeout=30,
    )
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "success":
        raise RuntimeError(f"Prometheus range query failed: {payload}")
    return payload["data"]["result"]


def series_name(metric: Dict, preferred_labels: Tuple[str, ...]) -> str:
    for label in preferred_labels:
        if metric.get(label):
            return str(metric[label])
    if metric:
        return ", ".join(f"{k}={v}" for k, v in sorted(metric.items()))
    return "value"


def range_to_frame(series: List[Dict], labels: Tuple[str, ...]) -> pd.DataFrame:
    rows = []
    for item in series:
        name = series_name(item.get("metric", {}), labels)
        for ts, val in item.get("values", []):
            rows.append(
                {
                    "ts": datetime.fromtimestamp(float(ts), tz=timezone.utc),
                    "series": name,
                    "value": float(val),
                }
            )
    if not rows:
        return pd.DataFrame(columns=["ts", "series", "value"])
    return pd.DataFrame(rows).dropna()


def instant_to_frame(series: List[Dict], labels: Tuple[str, ...]) -> pd.DataFrame:
    rows = []
    for item in series:
        metric = item.get("metric", {})
        _, raw_val = item.get("value", [None, "nan"])
        value = float(raw_val)
        if pd.isna(value):
            continue
        row = {"series": series_name(metric, labels), "value": value}
        row.update(metric)
        rows.append(row)
    return pd.DataFrame(rows)


def show_prom_timeseries(title: str, query: str, labels: Tuple[str, ...], start: datetime, end: datetime) -> None:
    st.subheader(title)
    data = prom_query_range(query, start, end)
    frame = range_to_frame(data, labels)
    if frame.empty:
        st.info("Pas de données sur cette métrique pour la période sélectionnée.")
        return
    pivot = frame.pivot_table(index="ts", columns="series", values="value", aggfunc="mean")
    st.line_chart(pivot, use_container_width=True)


@st.cache_data(show_spinner=False)
def load_gender_df() -> pd.DataFrame:
    df = pd.read_csv(CSV_4)
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df = df.dropna(subset=["Year", "Code", "Entity"])
    df["Year"] = df["Year"].astype(int)
    df["Code"] = df["Code"].astype(str).str.strip()
    df["Entity"] = df["Entity"].astype(str).str.strip()
    df = df[df["Code"].str.len() == 3]
    return df


@st.cache_data(show_spinner=False)
def load_indicator_long_df() -> pd.DataFrame:
    rows: List[Dict] = []

    if CSV_1.exists():
        d1 = pd.read_csv(CSV_1)
        for _, r in d1.iterrows():
            rows.append(
                {
                    "Entity": r.get("Entity"),
                    "Code": r.get("Code"),
                    "Year": r.get("Year"),
                    "indicator": "no_formal_education_pct",
                    "value": r.get("Share of population with no formal education, 1820-2020"),
                }
            )
            rows.append(
                {
                    "Entity": r.get("Entity"),
                    "Code": r.get("Code"),
                    "Year": r.get("Year"),
                    "indicator": "some_formal_education_pct",
                    "value": r.get("Share of population with some formal education, 1820-2020"),
                }
            )

    if CSV_2.exists():
        d2 = pd.read_csv(CSV_2)
        for _, r in d2.iterrows():
            rows.append(
                {
                    "Entity": r.get("Entity"),
                    "Code": r.get("Code"),
                    "Year": r.get("Year"),
                    "indicator": "learning_adjusted_years",
                    "value": r.get("Learning-Adjusted Years of School"),
                }
            )

    if CSV_3.exists():
        d3 = pd.read_csv(CSV_3)
        for _, r in d3.iterrows():
            rows.append(
                {
                    "Entity": r.get("Entity"),
                    "Code": r.get("Code"),
                    "Year": r.get("Year"),
                    "indicator": "out_of_school_male",
                    "value": r.get(
                        "Out-of-school children, adolescents and youth of primary and secondary school age, male (number)"
                    ),
                }
            )
            rows.append(
                {
                    "Entity": r.get("Entity"),
                    "Code": r.get("Code"),
                    "Year": r.get("Year"),
                    "indicator": "out_of_school_female",
                    "value": r.get(
                        "Out-of-school children, adolescents and youth of primary and secondary school age, female (number)"
                    ),
                }
            )

    if CSV_4.exists():
        d4 = pd.read_csv(CSV_4)
        for _, r in d4.iterrows():
            rows.extend(
                [
                    {
                        "Entity": r.get("Entity"),
                        "Code": r.get("Code"),
                        "Year": r.get("Year"),
                        "indicator": "tertiary_female",
                        "value": r.get("Combined gross enrolment ratio for tertiary education, female"),
                    },
                    {
                        "Entity": r.get("Entity"),
                        "Code": r.get("Code"),
                        "Year": r.get("Year"),
                        "indicator": "tertiary_male",
                        "value": r.get("Combined gross enrolment ratio for tertiary education, male"),
                    },
                    {
                        "Entity": r.get("Entity"),
                        "Code": r.get("Code"),
                        "Year": r.get("Year"),
                        "indicator": "secondary_female",
                        "value": r.get("Combined total net enrolment rate, secondary, female"),
                    },
                    {
                        "Entity": r.get("Entity"),
                        "Code": r.get("Code"),
                        "Year": r.get("Year"),
                        "indicator": "secondary_male",
                        "value": r.get("Combined total net enrolment rate, secondary, male"),
                    },
                    {
                        "Entity": r.get("Entity"),
                        "Code": r.get("Code"),
                        "Year": r.get("Year"),
                        "indicator": "primary_female",
                        "value": r.get("Combined total net enrolment rate, primary, female"),
                    },
                    {
                        "Entity": r.get("Entity"),
                        "Code": r.get("Code"),
                        "Year": r.get("Year"),
                        "indicator": "primary_male",
                        "value": r.get("Combined total net enrolment rate, primary, male"),
                    },
                ]
            )

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["value"] = pd.to_numeric(df["value"], errors="coerce")
    df = df.dropna(subset=["Year", "Code", "Entity", "indicator", "value"])
    df["Year"] = df["Year"].astype(int)
    df["Code"] = df["Code"].astype(str).str.strip()
    df["Entity"] = df["Entity"].astype(str).str.strip()
    df = df[df["Code"].str.len() == 3]
    return df


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def fetch_worldbank_indicator(indicator: str) -> pd.DataFrame:
    rows: List[Dict[str, Any]] = []
    page = 1
    while True:
        response = requests.get(
            f"{WORLD_BANK_API}/country/all/indicator/{indicator}",
            params={"format": "json", "per_page": 20000, "page": page},
            timeout=40,
        )
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list) or len(payload) < 2:
            break
        meta = payload[0] or {}
        data = payload[1] or []
        for item in data:
            code = str(item.get("countryiso3code") or "").strip().upper()
            year_raw = item.get("date")
            value = item.get("value")
            if len(code) != 3 or value is None:
                continue
            try:
                year = int(year_raw)
            except (TypeError, ValueError):
                continue
            rows.append({"Code": code, "Year": year, "value": float(value)})
        total_pages = int(meta.get("pages") or 1)
        if page >= total_pages:
            break
        page += 1

    return pd.DataFrame(rows)


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def fetch_happiness_df() -> pd.DataFrame:
    url = "https://ourworldindata.org/grapher/happiness-cantril-ladder.csv"
    response = requests.get(url, timeout=40)
    response.raise_for_status()
    raw = pd.read_csv(io.StringIO(response.text))
    if raw.empty:
        return pd.DataFrame(columns=["Code", "Year", "happiness_score", "happiness_index"])

    value_cols = [c for c in raw.columns if c not in ["Entity", "Code", "Year"]]
    if not value_cols:
        return pd.DataFrame(columns=["Code", "Year", "happiness_score", "happiness_index"])

    value_col = value_cols[0]
    preferred = [c for c in value_cols if ("cantril" in c.lower() or "happiness" in c.lower())]
    if preferred:
        value_col = preferred[0]

    df = raw[["Code", "Year", value_col]].copy()
    df = df.rename(columns={value_col: "happiness_score"})
    df["Code"] = df["Code"].astype(str).str.strip().str.upper()
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df["happiness_score"] = pd.to_numeric(df["happiness_score"], errors="coerce")
    df = df.dropna(subset=["Code", "Year", "happiness_score"])
    df["Year"] = df["Year"].astype(int)
    df = df[df["Code"].str.len() == 3]

    first_vals = df.sort_values("Year").groupby("Code", as_index=False)["happiness_score"].first()
    first_vals = first_vals.rename(columns={"happiness_score": "happiness_first"})
    df = df.merge(first_vals, on="Code", how="left")
    df["happiness_index"] = 100.0 * df["happiness_score"] / df["happiness_first"].replace(0, np.nan)
    return df[["Code", "Year", "happiness_score", "happiness_index"]]


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def fetch_longrun_gdp_pc_df() -> pd.DataFrame:
    urls = [
        "https://ourworldindata.org/grapher/gdp-per-capita-maddison-2020.csv",
        "https://ourworldindata.org/grapher/gdp-per-capita-maddison.csv",
        "https://ourworldindata.org/grapher/maddison-data-gdp-per-capita-in-2011us-single-benchmark.csv",
    ]
    for url in urls:
        try:
            response = requests.get(url, timeout=40)
            response.raise_for_status()
            raw = pd.read_csv(io.StringIO(response.text))
        except Exception:
            continue
        if raw.empty or not {"Code", "Year"}.issubset(raw.columns):
            continue
        value_cols = [c for c in raw.columns if c not in ["Entity", "Code", "Year"]]
        if not value_cols:
            continue
        preferred = [c for c in value_cols if ("gdp" in c.lower() and "capita" in c.lower())]
        value_col = preferred[0] if preferred else value_cols[0]
        df = raw[["Code", "Year", value_col]].copy()
        df = df.rename(columns={value_col: "gdp_pc_longrun"})
        df["Code"] = df["Code"].astype(str).str.strip().str.upper()
        df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
        df["gdp_pc_longrun"] = pd.to_numeric(df["gdp_pc_longrun"], errors="coerce")
        df = df.dropna(subset=["Code", "Year", "gdp_pc_longrun"])
        df["Year"] = df["Year"].astype(int)
        df = df[df["Code"].str.len() == 3]
        if not df.empty:
            return df[["Code", "Year", "gdp_pc_longrun"]]
    return pd.DataFrame(columns=["Code", "Year", "gdp_pc_longrun"])


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def fetch_longrun_population_df() -> pd.DataFrame:
    urls = [
        "https://ourworldindata.org/grapher/population.csv",
        "https://ourworldindata.org/grapher/population-historical.csv",
    ]
    for url in urls:
        try:
            response = requests.get(url, timeout=40)
            response.raise_for_status()
            raw = pd.read_csv(io.StringIO(response.text))
        except Exception:
            continue
        if raw.empty or not {"Code", "Year"}.issubset(raw.columns):
            continue
        value_cols = [c for c in raw.columns if c not in ["Entity", "Code", "Year"]]
        if not value_cols:
            continue
        preferred = [c for c in value_cols if ("population" in c.lower())]
        value_col = preferred[0] if preferred else value_cols[0]
        df = raw[["Code", "Year", value_col]].copy()
        df = df.rename(columns={value_col: "population_longrun"})
        df["Code"] = df["Code"].astype(str).str.strip().str.upper()
        df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
        df["population_longrun"] = pd.to_numeric(df["population_longrun"], errors="coerce")
        df = df.dropna(subset=["Code", "Year", "population_longrun"])
        df["Year"] = df["Year"].astype(int)
        df = df[df["Code"].str.len() == 3]
        if not df.empty:
            return df[["Code", "Year", "population_longrun"]]
    return pd.DataFrame(columns=["Code", "Year", "population_longrun"])


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def load_macro_country_df() -> pd.DataFrame:
    try:
        pop = fetch_worldbank_indicator("SP.POP.TOTL")
    except Exception:
        pop = pd.DataFrame(columns=["Code", "Year", "value"])
    try:
        pop_longrun = fetch_longrun_population_df()
    except Exception:
        pop_longrun = pd.DataFrame(columns=["Code", "Year", "population_longrun"])
    try:
        gdp = fetch_worldbank_indicator("NY.GDP.PCAP.KD")
    except Exception:
        gdp = pd.DataFrame(columns=["Code", "Year", "value"])
    try:
        gdp_longrun = fetch_longrun_gdp_pc_df()
    except Exception:
        gdp_longrun = pd.DataFrame(columns=["Code", "Year", "gdp_pc_longrun"])
    try:
        happiness = fetch_happiness_df()
    except Exception:
        happiness = pd.DataFrame(columns=["Code", "Year", "happiness_score", "happiness_index"])

    if pop.empty and pop_longrun.empty and gdp.empty and gdp_longrun.empty and happiness.empty:
        return pd.DataFrame(
            columns=["Code", "Year", "population", "population_millions", "gdp_pc_const", "gdp_index", "happiness_score", "happiness_index"]
        )

    if pop.empty:
        pop = pd.DataFrame(columns=["Code", "Year", "value"])
    if pop_longrun.empty:
        pop_longrun = pd.DataFrame(columns=["Code", "Year", "population_longrun"])
    if gdp.empty:
        gdp = pd.DataFrame(columns=["Code", "Year", "value"])

    pop = pop.rename(columns={"value": "population_wb"})
    pop = pop.merge(pop_longrun, on=["Code", "Year"], how="outer")
    pop["population"] = pd.to_numeric(pop["population_wb"], errors="coerce").combine_first(
        pd.to_numeric(pop["population_longrun"], errors="coerce")
    )
    pop = pop[["Code", "Year", "population"]]
    gdp = gdp.rename(columns={"value": "gdp_pc_wb"})
    if gdp_longrun.empty:
        gdp_longrun = pd.DataFrame(columns=["Code", "Year", "gdp_pc_longrun"])
    gdp = gdp.merge(gdp_longrun, on=["Code", "Year"], how="outer")
    gdp["gdp_pc_const"] = pd.to_numeric(gdp["gdp_pc_wb"], errors="coerce").combine_first(
        pd.to_numeric(gdp["gdp_pc_longrun"], errors="coerce")
    )
    gdp = gdp[["Code", "Year", "gdp_pc_const"]]

    df = pop.merge(gdp, on=["Code", "Year"], how="outer")
    if not happiness.empty:
        df = df.merge(happiness, on=["Code", "Year"], how="outer")
    else:
        df["happiness_score"] = np.nan
        df["happiness_index"] = np.nan

    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["gdp_pc_const"] = pd.to_numeric(df["gdp_pc_const"], errors="coerce")
    try:
        g_years = load_gender_df()["Year"]
        target_min_year = int(pd.to_numeric(g_years, errors="coerce").min())
        target_max_year = int(pd.to_numeric(g_years, errors="coerce").max())
    except Exception:
        target_min_year = int(pd.to_numeric(df["Year"], errors="coerce").min())
        target_max_year = int(pd.to_numeric(df["Year"], errors="coerce").max())

    expanded_parts: List[pd.DataFrame] = []
    for code, grp in df.groupby("Code", sort=False):
        part = grp.sort_values("Year").copy()
        part["Year"] = pd.to_numeric(part["Year"], errors="coerce")
        part = part.dropna(subset=["Year"])
        if part.empty:
            continue
        part["Year"] = part["Year"].astype(int)
        # Plusieurs sources macro peuvent produire des doublons (Code, Year):
        # on agrège avant reindex pour garantir un index unique par année.
        agg_map: Dict[str, str] = {}
        for col in ["population", "gdp_pc_const", "happiness_score", "happiness_index"]:
            if col in part.columns:
                agg_map[col] = "mean"
        part = part.groupby("Year", as_index=False).agg(agg_map)
        year_idx = pd.Index(range(target_min_year, target_max_year + 1), name="Year")
        part = part.set_index("Year").reindex(year_idx)
        part["Code"] = code
        pop_series = pd.to_numeric(part["population"], errors="coerce")
        part["population"] = pop_series.interpolate(limit_direction="both")
        gdp_series = pd.to_numeric(part["gdp_pc_const"], errors="coerce")
        part["gdp_pc_const"] = gdp_series.interpolate(limit_direction="both")
        expanded_parts.append(part.reset_index())
    if expanded_parts:
        df = pd.concat(expanded_parts, ignore_index=True)
    df["population"] = pd.to_numeric(df["population"], errors="coerce")
    df["gdp_pc_const"] = pd.to_numeric(df["gdp_pc_const"], errors="coerce")
    df["population_millions"] = df["population"] / 1_000_000.0

    first_gdp = (
        df.dropna(subset=["gdp_pc_const"])
        .sort_values("Year")
        .groupby("Code", as_index=False)["gdp_pc_const"]
        .first()
        .rename(columns={"gdp_pc_const": "gdp_first"})
    )
    df = df.merge(first_gdp, on="Code", how="left")
    df["gdp_index"] = 100.0 * df["gdp_pc_const"] / df["gdp_first"].replace(0, np.nan)
    df = df.drop(columns=["gdp_first"], errors="ignore")

    df["Code"] = df["Code"].astype(str).str.strip().str.upper()
    df["Year"] = pd.to_numeric(df["Year"], errors="coerce")
    df = df.dropna(subset=["Code", "Year"])
    df["Year"] = df["Year"].astype(int)
    df = df[df["Code"].str.len() == 3]
    return df.sort_values(["Code", "Year"]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def load_country_events_df() -> pd.DataFrame:
    columns = ["Code", "Entity", "year", "event_type", "title", "summary", "source_titles", "links"]
    if not COUNTRY_EVENTS_CSV.exists():
        return pd.DataFrame(columns=columns)

    df = pd.read_csv(COUNTRY_EVENTS_CSV)
    for col in columns:
        if col not in df.columns:
            df[col] = ""

    df["Code"] = df["Code"].astype(str).str.strip().str.upper()
    df["Entity"] = df["Entity"].astype(str).str.strip()
    df["event_type"] = df["event_type"].astype(str).str.strip().str.lower()
    df["title"] = df["title"].astype(str).str.strip()
    df["summary"] = df["summary"].astype(str).str.strip()
    df["source_titles"] = df["source_titles"].astype(str).str.strip()
    df["links"] = df["links"].astype(str).str.strip()
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df = df.dropna(subset=["Code", "title", "year"])
    df["year"] = df["year"].astype(int)
    df = df[df["Code"].str.len() == 3]
    df = df.sort_values(["Entity", "year", "title"]).reset_index(drop=True)
    return df[columns]


@st.cache_data(show_spinner=False, ttl=24 * 3600)
def load_country_centroids_df() -> pd.DataFrame:
    try:
        response = requests.get(
            f"{WORLD_BANK_API}/country",
            params={"format": "json", "per_page": 400},
            timeout=40,
        )
        response.raise_for_status()
        payload = response.json()
    except Exception:
        return pd.DataFrame(columns=["Code", "lat", "lon"])

    if not isinstance(payload, list) or len(payload) < 2:
        return pd.DataFrame(columns=["Code", "lat", "lon"])

    rows: List[Dict[str, Any]] = []
    for item in payload[1] or []:
        code = str(item.get("id") or "").strip().upper()
        lat = pd.to_numeric(item.get("latitude"), errors="coerce")
        lon = pd.to_numeric(item.get("longitude"), errors="coerce")
        if len(code) != 3 or pd.isna(lat) or pd.isna(lon):
            continue
        rows.append({"Code": code, "lat": float(lat), "lon": float(lon)})
    return pd.DataFrame(rows)


def get_country_center(code: Optional[str]) -> Optional[Tuple[float, float]]:
    if not code:
        return None
    centroids = load_country_centroids_df()
    if centroids.empty:
        return None
    row = centroids[centroids["Code"] == str(code).upper()]
    if row.empty:
        return None
    return float(row.iloc[0]["lat"]), float(row.iloc[0]["lon"])


def _parse_links(raw_links: str) -> List[str]:
    if raw_links is None:
        return []
    return [x.strip() for x in str(raw_links).split("|") if x.strip()]


def _parse_source_titles(raw_titles: str) -> List[str]:
    if raw_titles is None:
        return []
    return [x.strip() for x in str(raw_titles).split("|") if x.strip()]


def parse_sources(raw_titles: str, raw_links: str) -> List[Tuple[str, str]]:
    links = _parse_links(raw_links)
    titles = _parse_source_titles(raw_titles)
    if not links:
        return []
    if not titles:
        return [(f"Article {i+1}", url) for i, url in enumerate(links)]
    out: List[Tuple[str, str]] = []
    for i, url in enumerate(links):
        title = titles[i] if i < len(titles) else f"Article {i+1}"
        out.append((title, url))
    return out


SOURCES_MARKDOWN = """
1. [Our World in Data - Education](https://ourworldindata.org/education)
2. [World Bank - Population (SP.POP.TOTL)](https://api.worldbank.org/v2/country/all/indicator/SP.POP.TOTL)
3. [World Bank - GDP per capita (NY.GDP.PCAP.KD)](https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.KD)
4. [Our World in Data - Happiness (Cantril ladder)](https://ourworldindata.org/grapher/happiness-cantril-ladder.csv)
5. [Kaggle - Global Education](https://www.kaggle.com/datasets/imtkaggleteam/global-education)
"""


def render_sources_popover() -> None:
    with st.popover("Sources"):
        st.markdown(SOURCES_MARKDOWN)


def _window_mean_by_year(frame: pd.DataFrame, value_col: str, y_start: int, y_end: int) -> float:
    sub = frame[(frame["Year"] >= y_start) & (frame["Year"] <= y_end)][value_col]
    if sub.empty:
        return np.nan
    return float(pd.to_numeric(sub, errors="coerce").dropna().mean())


CYCLE_KEYS = {
    "Primaire": "primary",
    "Secondaire": "secondary",
    "Supérieur (tertiary)": "tertiary",
}

CYCLE_COLORS = {
    "Primaire": "#7AA874",
    "Secondaire": "#4C78A8",
    "Supérieur (tertiary)": "#E07BAA",
}


@st.cache_data(show_spinner=False)
def load_cycle_timeseries_df() -> pd.DataFrame:
    base = load_gender_df()
    rows: List[pd.DataFrame] = []
    for cycle_label, (female_col, male_col) in GENDER_METRICS.items():
        part = base[["Code", "Entity", "Year", female_col, male_col]].copy()
        part = part.rename(columns={female_col: "female", male_col: "male"})
        part["female"] = pd.to_numeric(part["female"], errors="coerce")
        part["male"] = pd.to_numeric(part["male"], errors="coerce")
        part["Year"] = pd.to_numeric(part["Year"], errors="coerce")
        part = part.dropna(subset=["Year"])
        part["Year"] = part["Year"].astype(int)
        part["cycle"] = cycle_label
        part = (
            part.groupby(["Code", "Entity", "cycle", "Year"], as_index=False)[["female", "male"]]
            .mean()
            .sort_values(["Code", "cycle", "Year"])
        )
        rows.append(part)

    if not rows:
        return pd.DataFrame(columns=["Code", "Entity", "cycle", "Year", "female", "male", "gap_f_m"])

    df = pd.concat(rows, ignore_index=True)
    df["gap_f_m"] = pd.to_numeric(df["female"], errors="coerce") - pd.to_numeric(df["male"], errors="coerce")
    df = df.dropna(subset=["female", "male", "gap_f_m"])
    df["Year"] = df["Year"].astype(int)
    return df.sort_values(["Code", "cycle", "Year"]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def get_events_by_country_map() -> Dict[str, pd.DataFrame]:
    events = load_country_events_df()
    global_events = events[events["Code"] == "GLB"].copy()
    country_events = events[events["Code"] != "GLB"].copy()

    all_codes = sorted(load_gender_df()["Code"].astype(str).str.upper().unique().tolist())
    mapping: Dict[str, pd.DataFrame] = {}
    for code in all_codes:
        local = country_events[country_events["Code"] == code]
        merged = pd.concat([local, global_events], ignore_index=True).sort_values(["year", "title"]).reset_index(drop=True)
        mapping[code] = merged
    return mapping


def build_country_event_view(
    country_cycles: pd.DataFrame,
    events_country: pd.DataFrame,
    metric_col: str,
    reference_cycle: Optional[str],
    candidate_cycles: Optional[List[str]] = None,
) -> pd.DataFrame:
    if country_cycles.empty or events_country.empty or not reference_cycle:
        return pd.DataFrame()

    rows: List[Dict[str, Any]] = []
    events_reset = events_country.reset_index(drop=True)
    for idx, ev in events_reset.iterrows():
        year = int(ev["year"])
        values_now: Dict[str, float] = {}
        deltas_3y: Dict[str, float] = {}

        for cycle_label in GENDER_METRICS.keys():
            series = country_cycles[country_cycles["cycle"] == cycle_label]
            val_now = _window_mean_by_year(series, metric_col, year, year)
            if pd.isna(val_now):
                val_now = _window_mean_by_year(series, metric_col, year - 1, year + 1)
            pre = _window_mean_by_year(series, metric_col, year - 3, year - 1)
            post = _window_mean_by_year(series, metric_col, year + 1, year + 3)
            delta = post - pre if pd.notna(pre) and pd.notna(post) else np.nan
            values_now[cycle_label] = val_now
            deltas_3y[cycle_label] = delta

        ordered_candidates = candidate_cycles or [reference_cycle]
        marker_y = values_now.get(reference_cycle, np.nan)
        if pd.isna(marker_y):
            for cycle_label in ordered_candidates:
                if pd.notna(values_now.get(cycle_label, np.nan)):
                    marker_y = values_now[cycle_label]
                    break

        src_pairs = parse_sources(ev.get("source_titles", ""), ev.get("links", ""))
        src_titles_short = "; ".join([t for t, _ in src_pairs[:2]]) if src_pairs else "Aucune source"

        rows.append(
            {
                "event_id": int(idx),
                "year": year,
                "event_type": ev.get("event_type", "other") or "other",
                "title": ev.get("title", ""),
                "summary": ev.get("summary", ""),
                "source_titles": ev.get("source_titles", ""),
                "links": ev.get("links", ""),
                "sources_short": src_titles_short,
                "marker_y": marker_y,
                "delta_primary_3y": deltas_3y.get("Primaire", np.nan),
                "delta_secondary_3y": deltas_3y.get("Secondaire", np.nan),
                "delta_tertiary_3y": deltas_3y.get("Supérieur (tertiary)", np.nan),
            }
        )

    out = pd.DataFrame(rows)
    if out.empty:
        return out

    out["event_type"] = out["event_type"].astype(str).str.lower()
    out["event_type"] = out["event_type"].where(out["event_type"].isin(EVENT_TYPE_COLORS.keys()), "other")
    out = out.dropna(subset=["marker_y"])
    return out.sort_values(["year", "title"]).reset_index(drop=True)


def _extract_point_list(selection_state: Any) -> List[Dict[str, Any]]:
    if selection_state is None:
        return []
    if hasattr(selection_state, "selection"):
        selection = getattr(selection_state, "selection")
    elif isinstance(selection_state, dict):
        selection = selection_state.get("selection", {})
    else:
        return []
    if hasattr(selection, "get"):
        return selection.get("points", []) or []
    return []


def get_selected_country_code(selection_state: Any) -> Optional[str]:
    points = _extract_point_list(selection_state)
    # Plotly peut conserver plusieurs points sélectionnés; on prend le plus récent.
    for point in reversed(points):
        code = point.get("location")
        if isinstance(code, str) and len(code) == 3:
            return code.upper()
    return None


def get_selected_event_id(
    selection_state: Any,
    events_view: Optional[pd.DataFrame] = None,
    event_curve_number: Optional[int] = None,
) -> Optional[int]:
    points = _extract_point_list(selection_state)
    if not points:
        return None

    indexed_events: Optional[pd.DataFrame] = None
    if isinstance(events_view, pd.DataFrame) and not events_view.empty and "event_id" in events_view.columns:
        indexed_events = events_view.reset_index(drop=True).copy()
        indexed_events["event_id"] = pd.to_numeric(indexed_events["event_id"], errors="coerce")

    for point in reversed(points):
        if event_curve_number is not None:
            curve_number = point.get("curveNumber")
            if curve_number is not None:
                try:
                    if int(curve_number) != int(event_curve_number):
                        continue
                except (TypeError, ValueError):
                    continue

        custom = point.get("customdata")
        if isinstance(custom, (list, tuple)) and custom:
            try:
                return int(custom[0])
            except (TypeError, ValueError):
                continue
        try:
            return int(custom)
        except (TypeError, ValueError):
            pass

        if indexed_events is None:
            continue

        # Fallback 1: index du point dans la trace des événements.
        for key in ("pointIndex", "pointNumber", "point_index", "point_number"):
            idx_val = point.get(key)
            try:
                idx = int(idx_val)
            except (TypeError, ValueError):
                continue
            if 0 <= idx < len(indexed_events):
                event_id_val = pd.to_numeric(pd.Series([indexed_events.iloc[idx]["event_id"]]), errors="coerce").iloc[0]
                if pd.notna(event_id_val):
                    return int(event_id_val)

        # Fallback 2: combinaison année + titre.
        candidate = indexed_events.copy()
        x_val = point.get("x")
        try:
            year_val = int(float(x_val))
            if "year" in candidate.columns:
                year_series = pd.to_numeric(candidate["year"], errors="coerce").astype("Int64")
                candidate = candidate[year_series == year_val]
        except (TypeError, ValueError):
            pass

        point_title = str(point.get("text", "")).strip()
        if point_title and "title" in candidate.columns:
            title_mask = candidate["title"].astype(str).str.strip().str.lower() == point_title.lower()
            if title_mask.any():
                candidate = candidate[title_mask]

        if not candidate.empty:
            event_id_val = pd.to_numeric(pd.Series([candidate.iloc[0]["event_id"]]), errors="coerce").iloc[0]
            if pd.notna(event_id_val):
                return int(event_id_val)
    return None


def get_selected_map_event_hint(selection_state: Any) -> Optional[Tuple[str, int, str]]:
    points = _extract_point_list(selection_state)
    for point in reversed(points):
        code = point.get("location")
        if not (isinstance(code, str) and len(code) == 3):
            continue
        custom = point.get("customdata")
        # On ne prend que les marqueurs d'evenements de la carte:
        # customdata attendu = [latest_year:int, latest_title:str]
        if (
            isinstance(custom, (list, tuple))
            and len(custom) >= 2
            and isinstance(custom[1], str)
            and str(custom[1]).strip() != ""
        ):
            try:
                return code.upper(), int(float(custom[0])), str(custom[1]).strip()
            except (TypeError, ValueError):
                continue
    return None


def make_country_events_figure(
    country_cycles: pd.DataFrame,
    events_view: pd.DataFrame,
    country_name: str,
    level: str,
    metric_col: str,
    metric_label: str,
    selected_cycles: List[str],
    macro_country: pd.DataFrame,
    selected_macro: List[str],
    show_event_markers: bool,
) -> go.Figure:
    def has_signal(series: pd.Series) -> bool:
        s = pd.to_numeric(series, errors="coerce").dropna()
        return len(s) >= 2 and s.nunique() > 1

    fig = go.Figure()
    pop_added = False
    macro_index_added = False

    for cycle_label in selected_cycles:
        part = country_cycles[country_cycles["cycle"] == cycle_label].copy().sort_values("Year")
        if part.empty or not has_signal(part[metric_col]):
            continue
        fig.add_trace(
            go.Scatter(
                x=part["Year"],
                y=part[metric_col],
                mode="lines",
                name=cycle_label,
                line=dict(color=CYCLE_COLORS.get(cycle_label, PALETTE["green_dark"]), width=2),
                hovertemplate=f"Cycle : {cycle_label}<br>Année : %{{x}}<br>{metric_label} : %{{y:.2f}}<extra></extra>",
            )
        )

    if "Population (millions)" in selected_macro and not macro_country.empty and has_signal(macro_country["population_millions"]):
        fig.add_trace(
            go.Scatter(
                x=macro_country["Year"],
                y=macro_country["population_millions"],
                mode="lines",
                name="Population (millions)",
                line=dict(color="#264653", width=2, dash="dot"),
                yaxis="y2",
                hovertemplate="Année : %{x}<br>Population : %{y:.2f} M<extra></extra>",
            )
        )
        pop_added = True

    if "PIB (indice base100)" in selected_macro and not macro_country.empty and has_signal(macro_country["gdp_index"]):
        fig.add_trace(
            go.Scatter(
                x=macro_country["Year"],
                y=macro_country["gdp_index"],
                mode="lines",
                name="PIB (indice base100)",
                line=dict(color="#9467BD", width=2, dash="dash"),
                yaxis="y3",
                hovertemplate="Année : %{x}<br>Indice PIB : %{y:.2f}<extra></extra>",
            )
        )
        macro_index_added = True

    if "Bonheur (indice base100)" in selected_macro and not macro_country.empty and has_signal(macro_country["happiness_index"]):
        fig.add_trace(
            go.Scatter(
                x=macro_country["Year"],
                y=macro_country["happiness_index"],
                mode="lines",
                name="Bonheur (indice base100)",
                line=dict(color="#2A9D8F", width=2, dash="longdash"),
                yaxis="y3",
                hovertemplate="Année : %{x}<br>Indice bonheur : %{y:.2f}<extra></extra>",
            )
        )
        macro_index_added = True

    if show_event_markers and not events_view.empty:
        marker_colors = [EVENT_TYPE_COLORS.get(t, EVENT_TYPE_COLORS["other"]) for t in events_view["event_type"]]
        fig.add_trace(
            go.Scatter(
                x=events_view["year"],
                y=events_view["marker_y"],
                mode="markers",
                name="Evenements",
                marker=dict(size=12, color=marker_colors, line=dict(color="#ffffff", width=1)),
                customdata=events_view[
                    ["event_id", "event_type", "summary", "sources_short", "delta_primary_3y", "delta_secondary_3y", "delta_tertiary_3y"]
                ].values,
                text=events_view["title"].fillna(""),
                hovertemplate=(
                    "<b>%{text}</b><br>"
                    "Année : %{x}<br>"
                    "Type : %{customdata[1]}<br>"
                    "Résumé : %{customdata[2]}<br>"
                    "Sources : %{customdata[3]}<br>"
                    "Valeur courbe de référence : %{y:.2f}<br>"
                    "Delta 3 ans primaire : %{customdata[4]:.2f}<br>"
                    "Delta 3 ans secondaire : %{customdata[5]:.2f}<br>"
                    "Delta 3 ans supérieur : %{customdata[6]:.2f}<br>"
                    "Cliquer la pastille pour ouvrir les liens<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title=f"Fresque géopolitique et éducation - {country_name} ({level})",
        height=400,
        margin=dict(l=20, r=90, t=78, b=30),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#f8f2e9",
        font=dict(color=PALETTE["brown"]),
        xaxis_title="Année",
        yaxis_title=metric_label,
        yaxis2=dict(
            title="Population (millions)",
            overlaying="y",
            side="right",
            showgrid=False,
            rangemode="tozero",
            visible=pop_added,
        ),
        yaxis3=dict(
            title="Indices macro (base100)",
            overlaying="y",
            side="right",
            position=0.96,
            showgrid=False,
            rangemode="tozero",
            visible=macro_index_added,
        ),
        clickmode="event+select",
        legend=dict(orientation="h", yanchor="bottom", y=1.01, x=0.0),
        hoverlabel=dict(bgcolor="#fff8ee", font=dict(color=PALETTE["brown"])),
    )
    return fig


def build_gender_timeseries(df: pd.DataFrame, female_col: str, male_col: str) -> pd.DataFrame:
    selected = df[["Entity", "Code", "Year", female_col, male_col]].copy()
    selected = selected.rename(columns={female_col: "female", male_col: "male"})
    selected["female"] = pd.to_numeric(selected["female"], errors="coerce")
    selected["male"] = pd.to_numeric(selected["male"], errors="coerce")
    selected = selected.dropna(subset=["female", "male"])
    if selected.empty:
        return selected

    grouped = selected.groupby(["Code", "Entity", "Year"], as_index=False)[["female", "male"]].mean()
    grouped["gap_f_m"] = grouped["female"] - grouped["male"]
    grouped["gap_abs"] = grouped["gap_f_m"].abs()

    # Quantité de données historiques par pays (information de fiabilité).
    female_counts = df.groupby("Code")[female_col].count().rename("female_count")
    male_counts = df.groupby("Code")[male_col].count().rename("male_count")
    grouped = grouped.merge(female_counts, on="Code", how="left")
    grouped = grouped.merge(male_counts, on="Code", how="left")
    grouped["female_count"] = grouped["female_count"].fillna(0)
    grouped["male_count"] = grouped["male_count"].fillna(0)
    grouped["data_volume"] = (grouped["female_count"] + grouped["male_count"]) / 2.0
    grouped["female_male_ratio"] = grouped["female"] / grouped["male"].replace(0, np.nan)
    return grouped


def make_gender_comparison_globe(df: pd.DataFrame, title: str, projection_type: str = "natural earth") -> go.Figure:
    # Globe unique de comparaison:
    # bleu => hommes > femmes, rose => femmes > hommes, creme => proche de l'equilibre.
    max_abs_gap = float(df["gap_f_m"].abs().max()) if not df.empty else 1.0
    if max_abs_gap == 0:
        max_abs_gap = 1.0

    colorscale = [
        [0.0, PALETTE["blue_male"]],
        [0.5, "#F4E5D2"],
        [1.0, PALETTE["pink_female"]],
    ]

    fig = px.choropleth(
        df,
        locations="Code",
        color="gap_f_m",
        hover_name="Entity",
        hover_data={
            "Code": True,
            "female": ":.2f",
            "male": ":.2f",
            "gap_f_m": ":.2f",
            "gap_abs": ":.2f",
            "female_male_ratio": ":.2f",
            "data_volume": ":.0f",
        },
        color_continuous_scale=colorscale,
        projection="orthographic",
        title=title,
        range_color=[-max_abs_gap, max_abs_gap],
    )
    fig.update_geos(
        projection_type=projection_type,
        showcoastlines=True,
        coastlinecolor="#8d7a6b",
        showland=True,
        landcolor="#f4eee3",
        showcountries=True,
        countrycolor="#cbbca5",
        bgcolor="rgba(0,0,0,0)",
    )
    fig.update_layout(
        margin=dict(l=0, r=0, t=45, b=0),
        autosize=True,
        height=460,
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=PALETTE["brown"]),
        coloraxis_colorbar=dict(title="Écart F-H"),
    )
    return fig


def _fill_annual_gaps_median(time_df: pd.DataFrame) -> pd.DataFrame:
    if time_df.empty:
        return time_df

    year_min = int(time_df["Year"].min())
    year_max = int(time_df["Year"].max())
    all_years = pd.Index(range(year_min, year_max + 1), name="Year")
    numeric_cols = [col for col in ["female", "male", "female_count", "male_count", "data_volume"] if col in time_df.columns]

    filled_parts: List[pd.DataFrame] = []
    grouped = time_df.groupby(["Code", "Entity"], as_index=False, sort=False)
    for (code, entity), group in grouped:
        last_real_year = int(pd.to_numeric(group["Year"], errors="coerce").max())
        part = group.sort_values("Year").set_index("Year").reindex(all_years)
        part["Code"] = code
        part["Entity"] = entity
        part["last_real_year"] = last_real_year

        for col in numeric_cols:
            s = pd.to_numeric(part[col], errors="coerce")
            prev_vals = s.ffill()
            next_vals = s.bfill()
            median_vals = pd.concat([prev_vals, next_vals], axis=1).median(axis=1, skipna=True)
            part[col] = s.fillna(median_vals).fillna(prev_vals).fillna(next_vals)

        filled_parts.append(part.reset_index())

    filled = pd.concat(filled_parts, ignore_index=True)
    filled = filled.dropna(subset=["female", "male"])
    filled["gap_f_m"] = filled["female"] - filled["male"]
    filled["gap_abs"] = filled["gap_f_m"].abs()
    filled["female_male_ratio"] = filled["female"] / filled["male"].replace(0, np.nan)
    filled["Year"] = filled["Year"].astype(int)
    return filled.sort_values(["Year", "Code"]).reset_index(drop=True)


@st.cache_data(show_spinner=False)
def get_gender_timeseries_for_level(level: str) -> pd.DataFrame:
    base_df = load_gender_df()
    female_col, male_col = GENDER_METRICS[level]
    time_df = build_gender_timeseries(base_df, female_col, male_col)
    if time_df.empty:
        return time_df
    return _fill_annual_gaps_median(time_df)



def _make_choropleth_trace(frame_df: pd.DataFrame, max_abs_gap: float) -> go.Choropleth:
    safe_df = frame_df.copy()
    if safe_df.empty:
        safe_df = pd.DataFrame(
            columns=["Code", "gap_f_m", "Entity", "female", "male", "gap_abs", "female_male_ratio", "data_volume"]
        )
    return go.Choropleth(
        locations=safe_df["Code"],
        z=safe_df["gap_f_m"],
        text=safe_df["Entity"],
        customdata=safe_df[["female", "male", "gap_f_m", "gap_abs", "female_male_ratio", "data_volume"]],
        colorscale=[
            [0.0, PALETTE["blue_male"]],
            [0.5, "#F4E5D2"],
            [1.0, PALETTE["pink_female"]],
        ],
        zmin=-max_abs_gap,
        zmax=max_abs_gap,
        colorbar=dict(
            title=dict(text="Disparité F-H<br>(points)"),
            x=0.038,
            xanchor="left",
            y=0.62,
            yanchor="middle",
            len=0.74,
            thickness=18,
            ticksuffix=" pt",
        ),
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Femmes: %{customdata[0]:.2f}<br>"
            "Hommes: %{customdata[1]:.2f}<br>"
            "Écart F-H: %{customdata[2]:.2f}<br>"
            "Écart absolu: %{customdata[3]:.2f}<br>"
            "Ratio F/H: %{customdata[4]:.2f}<br>"
            "Volume données: %{customdata[5]:.0f}<extra></extra>"
        ),
    )


def _compute_fadeout_rows(frame_df: pd.DataFrame, year: int, stale_years: int = 50) -> pd.DataFrame:
    if frame_df.empty or "last_real_year" not in frame_df.columns:
        return pd.DataFrame(columns=frame_df.columns)
    work = frame_df.copy()
    work["last_real_year"] = pd.to_numeric(work["last_real_year"], errors="coerce")
    work["years_without_data"] = float(year) - work["last_real_year"]
    # Au-dela de stale_years sans nouvelles donnees, on demarre une attenuation progressive.
    fade_mask = work["last_real_year"].notna() & (work["years_without_data"] > stale_years)
    fade = work[fade_mask].copy()
    if fade.empty:
        return fade
    fade["fade_strength"] = ((fade["years_without_data"] - stale_years) / 40.0).clip(lower=0.0, upper=1.0)
    fade["fade_opacity"] = pd.to_numeric(fade["fade_strength"], errors="coerce").fillna(0.0)
    return fade


def _make_fadeout_overlay_trace(fade_df: pd.DataFrame) -> go.Choropleth:
    safe_df = fade_df.copy()
    if safe_df.empty:
        safe_df = pd.DataFrame(columns=["Code", "Entity", "last_real_year", "years_without_data", "fade_strength"])
    fade_strength = pd.to_numeric(safe_df.get("fade_strength", pd.Series(dtype=float)), errors="coerce").fillna(0.0)
    return go.Choropleth(
        locations=safe_df.get("Code", pd.Series(dtype=str)),
        z=fade_strength,
        text=safe_df.get("Entity", pd.Series(dtype=str)),
        customdata=safe_df[["last_real_year", "years_without_data"]] if not safe_df.empty else None,
        colorscale=[
            [0.0, "rgba(244,229,210,0.0)"],
            [1.0, "rgba(244,229,210,1.0)"],
        ],
        zmin=0,
        zmax=1,
        showscale=False,
        marker=dict(line=dict(color="#d8cdb9", width=0.5)),
        hovertemplate=(
            "<b>%{text}</b><br>"
            "Statut: absence de données > 50 ans<br>"
            "Dernière donnée: %{customdata[0]:.0f}<br>"
            "Années sans données: %{customdata[1]:.0f}<extra></extra>"
        ),
    )


def _build_map_event_markers(events_df: pd.DataFrame, year: int) -> pd.DataFrame:
    if events_df.empty:
        return pd.DataFrame(columns=["Code", "Entity", "title", "year", "opacity", "size"])

    active = events_df.copy()
    active["year"] = pd.to_numeric(active["year"], errors="coerce")
    active = active.dropna(subset=["year", "Code", "title"])
    if active.empty:
        return pd.DataFrame(columns=["Code", "Entity", "title", "year", "opacity", "size"])
    active["year"] = active["year"].astype(int)
    active = active[(active["year"] <= year) & (active["year"] >= year - 2)].copy()
    if active.empty:
        return pd.DataFrame(columns=["Code", "Entity", "title", "year", "opacity", "size"])

    active["age"] = year - active["year"]
    grouped = (
        active.groupby(["Code", "Entity"], as_index=False)
        .agg(
            event_count=("title", "count"),
            latest_year=("year", "max"),
            min_age=("age", "min"),
            titles=("title", lambda s: " | ".join(list(dict.fromkeys([str(x) for x in s if str(x).strip()]))[:3])),
        )
        .sort_values(["event_count", "latest_year"], ascending=[False, False])
    )
    latest_rows = (
        active.sort_values(["Code", "year", "title"])
        .groupby("Code", as_index=False)
        .tail(1)[["Code", "title"]]
        .rename(columns={"title": "latest_title"})
    )
    grouped = grouped.merge(latest_rows, on="Code", how="left")
    grouped["opacity"] = (1.0 - (grouped["min_age"] / 3.0)).clip(lower=0.2, upper=1.0)
    grouped["size"] = (10.0 + grouped["event_count"] * 1.6 - grouped["min_age"] * 1.8).clip(lower=8.0, upper=20.0)
    grouped["hover"] = (
        grouped["Entity"].astype(str)
        + "<br>Événements actifs (3 ans): "
        + grouped["event_count"].astype(str)
        + "<br>Dernier événement: "
        + grouped["latest_year"].astype(str)
        + "<br>"
        + grouped["titles"].astype(str)
    )
    return grouped


def _make_event_scattergeo_trace(marker_df: pd.DataFrame) -> go.Scattergeo:
    if marker_df.empty:
        marker_df = pd.DataFrame(columns=["Code", "hover", "size", "opacity", "latest_year", "latest_title"])
    locations = marker_df.get("Code", pd.Series(dtype=str)).astype(str).tolist()
    sizes = pd.to_numeric(marker_df.get("size", pd.Series(dtype=float)), errors="coerce").fillna(9.0).tolist()
    opacities = pd.to_numeric(marker_df.get("opacity", pd.Series(dtype=float)), errors="coerce").fillna(0.5).tolist()
    hover_text = marker_df.get("hover", pd.Series(dtype=str)).astype(str).tolist()
    latest_year = pd.to_numeric(marker_df.get("latest_year", pd.Series(dtype=float)), errors="coerce").fillna(-1).astype(int).tolist()
    latest_title = marker_df.get("latest_title", pd.Series(dtype=str)).astype(str).fillna("").tolist()
    custom = [[y, t] for y, t in zip(latest_year, latest_title)]
    return go.Scattergeo(
        locations=locations,
        locationmode="ISO-3",
        mode="markers",
        marker=dict(
            size=sizes,
            color=PALETTE["green_dark"],
            opacity=opacities,
            line=dict(color="#ffffff", width=1),
        ),
        text=hover_text,
        customdata=custom,
        name="Événements actifs",
        hovertemplate="%{text}<extra></extra>",
    )


def make_gender_animation_figure(
    time_df: pd.DataFrame,
    level: str,
    years: List[int],
    focus_code: Optional[str] = None,
    map_events_df: Optional[pd.DataFrame] = None,
    uirevision_key: Optional[str] = None,
) -> go.Figure:
    if time_df.empty or not years:
        return go.Figure()

    ordered_years = sorted(years)
    first_year = ordered_years[0]
    center = get_country_center(focus_code)
    focus_filter_only = bool(focus_code) and center is None
    max_abs_gap = float(time_df["gap_f_m"].abs().max())
    if max_abs_gap == 0:
        max_abs_gap = 1.0

    first_df = time_df[time_df["Year"] == first_year]
    if focus_filter_only:
        first_df = first_df[first_df["Code"] == str(focus_code).upper()]
    base_trace = _make_choropleth_trace(first_df, max_abs_gap)
    first_fade = _compute_fadeout_rows(first_df, first_year, stale_years=50)
    base_fade = _make_fadeout_overlay_trace(first_fade)
    cleaned_events = (
        map_events_df.copy()
        if map_events_df is not None
        else pd.DataFrame(columns=["Code", "Entity", "year", "title"])
    )
    if not cleaned_events.empty:
        cleaned_events["Code"] = cleaned_events["Code"].astype(str).str.upper().str.strip()
        cleaned_events = cleaned_events[(cleaned_events["Code"].str.len() == 3) & (cleaned_events["Code"] != "GLB")]
    first_markers = _build_map_event_markers(cleaned_events, first_year)
    base_events = _make_event_scattergeo_trace(first_markers)

    frames: List[go.Frame] = []
    for year in ordered_years:
        frame_df = time_df[time_df["Year"] == year]
        if focus_filter_only:
            frame_df = frame_df[frame_df["Code"] == str(focus_code).upper()]
        frame_fade = _compute_fadeout_rows(frame_df, year, stale_years=50)
        marker_df = _build_map_event_markers(cleaned_events, year)
        if focus_filter_only:
            marker_df = marker_df[marker_df["Code"] == str(focus_code).upper()]
        frames.append(
            go.Frame(
                data=[
                    _make_choropleth_trace(frame_df, max_abs_gap),
                    _make_fadeout_overlay_trace(frame_fade),
                    _make_event_scattergeo_trace(marker_df),
                ],
                name=str(year),
                layout=go.Layout(title_text=f"Carte mondiale Femmes vs Hommes - {level} ({year})"),
            )
        )

    year_steps = []
    for year in ordered_years:
        year_steps.append(
            {
                "label": str(year),
                "method": "animate",
                "args": [
                    [str(year)],
                    {
                        "mode": "immediate",
                        "frame": {"duration": 0, "redraw": True},
                        "transition": {"duration": 0},
                    },
                ],
            }
        )

    reverse_years = [str(year) for year in reversed(ordered_years)]
    forward_years = [str(year) for year in ordered_years]

    fig = go.Figure(data=[base_trace, base_fade, base_events], frames=frames)
    geo_params: Dict[str, Any] = dict(
        projection_type="natural earth",
        showcoastlines=True,
        coastlinecolor="#8d7a6b",
        showland=True,
        landcolor="#f4eee3",
        showcountries=True,
        countrycolor="#cbbca5",
        bgcolor="rgba(0,0,0,0)",
        # Reserve explicit top space so timeline/buttons never touch the map.
        domain={"x": [0.12, 1.0], "y": [0.05, 0.94]},
    )
    if center is not None:
        geo_params["center"] = {"lat": center[0], "lon": center[1]}
        geo_params["projection_scale"] = 4.0
    elif focus_filter_only:
        geo_params["fitbounds"] = "locations"
    fig.update_geos(**geo_params)
    fig.update_layout(
        title=dict(
            text=f"Carte mondiale Femmes vs Hommes - {level} ({first_year})",
            x=0.02,
            xanchor="left",
            y=1.0,
            yanchor="top",
        ),
        margin=dict(l=90, r=20, t=170, b=0),
        height=940,
        autosize=True,
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color=PALETTE["brown"]),
        uirevision=uirevision_key or f"map_anim_{level}",
        annotations=[
            {
                "xref": "paper",
                "yref": "paper",
                "x": 0.035,
                "y": 0.03,
                "showarrow": False,
                "align": "left",
                "text": (
                    "Unité: points de pourcentage (pp)<br>"
                    "Calcul: disparité = taux_femmes(%) - taux_hommes(%)"
                ),
                "font": {"size": 11, "color": PALETTE["brown"]},
                "bgcolor": "rgba(250,246,238,0.94)",
                "bordercolor": "#cbbca5",
                "borderwidth": 1,
                "borderpad": 4,
            }
        ],
        updatemenus=[
            {
                "type": "buttons",
                "showactive": False,
                "direction": "left",
                "x": 0.0,
                "y": 1.16,
                "xanchor": "left",
                "yanchor": "top",
                "pad": {"r": 8, "t": 0, "b": 0},
                "buttons": [
                    {
                        "label": "<< x2",
                        "method": "animate",
                        "args": [
                            reverse_years,
                            {
                                "frame": {"duration": 333, "redraw": True},
                                "transition": {"duration": 160},
                                "mode": "immediate",
                                "fromcurrent": True,
                            },
                        ],
                    },
                    {
                        "label": "< x1",
                        "method": "animate",
                        "args": [
                            reverse_years,
                            {
                                "frame": {"duration": 1000, "redraw": True},
                                "transition": {"duration": 350},
                                "mode": "immediate",
                                "fromcurrent": True,
                            },
                        ],
                    },
                    {
                        "label": "||",
                        "method": "animate",
                        "args": [[None], {"frame": {"duration": 0, "redraw": False}, "transition": {"duration": 0}, "mode": "immediate"}],
                    },
                    {
                        "label": "> x1",
                        "method": "animate",
                        "args": [
                            forward_years,
                            {
                                "frame": {"duration": 1000, "redraw": True},
                                "transition": {"duration": 350},
                                "mode": "immediate",
                                "fromcurrent": True,
                            },
                        ],
                    },
                    {
                        "label": ">> x2",
                        "method": "animate",
                        "args": [
                            forward_years,
                            {
                                "frame": {"duration": 333, "redraw": True},
                                "transition": {"duration": 160},
                                "mode": "immediate",
                                "fromcurrent": True,
                            },
                        ],
                    },
                ],
            }
        ],
        sliders=[
            {
                "active": 0,
                "x": 0.24,
                "y": 1.16,
                "len": 0.72,
                "currentvalue": {"prefix": "Année: "},
                "pad": {"b": 0, "t": 0},
                "steps": year_steps,
            }
        ],
    )
    return fig


def show_data_tab() -> None:
    if not CSV_4.exists():
        st.error(f"Fichier absent: {CSV_4}")
        return

    if "map_recenter_pending" not in st.session_state:
        st.session_state["map_recenter_pending"] = True
    if "map_uirevision_seed" not in st.session_state:
        st.session_state["map_uirevision_seed"] = 0
    if "map_level" not in st.session_state:
        st.session_state["map_level"] = "Primaire" if "Primaire" in GENDER_METRICS else list(GENDER_METRICS.keys())[0]
    if "selected_country_code" not in st.session_state:
        st.session_state["selected_country_code"] = None
    if "initial_global_view_done" not in st.session_state:
        st.session_state["selected_country_code"] = None
        st.session_state["map_recenter_pending"] = False
        st.session_state["initial_global_view_done"] = True

    st.markdown("## Cartographie mondiale des disparités éducatives femmes-hommes")
    st.caption("Visualisation annuelle interactive par pays.")
    st.markdown(
        "<span style='color:#4C78A8;'><b>Hommes</b></span> "
        "<span style='color:#6E4B3A;'>vs</span> "
        "<span style='color:#E07BAA;'><b>Femmes</b></span>",
        unsafe_allow_html=True,
    )

    map_events_df = load_country_events_df()
    level = str(st.session_state.get("map_level"))
    level_options = list(GENDER_METRICS.keys())
    if level not in GENDER_METRICS:
        level = "Primaire" if "Primaire" in GENDER_METRICS else level_options[0]
        st.session_state["map_level"] = level
    level_after = st.selectbox(
        "Indicateur à cartographier",
        options=level_options,
        index=level_options.index(level),
        key="map_level_selector",
    )
    if level_after != level:
        st.session_state["map_level"] = level_after
        st.session_state["map_recenter_pending"] = True
        st.rerun()
    level = level_after

    # Chargement en cache + remplissage année par année des trous de données.
    time_df = get_gender_timeseries_for_level(level)
    if time_df.empty:
        st.info("Pas de données femmes/hommes pour ce filtre.")
        return

    years = sorted(time_df["Year"].unique().tolist())

    country_options = (
        time_df[["Code", "Entity"]]
        .drop_duplicates()
        .sort_values("Entity")
        .reset_index(drop=True)
    )
    code_to_entity = dict(zip(country_options["Code"], country_options["Entity"]))
    entity_to_code = dict(zip(country_options["Entity"], country_options["Code"]))

    preselected_code = st.session_state.get("selected_country_code")
    if preselected_code not in code_to_entity:
        preselected_code = None

    st.subheader("Navigation temporelle")
    recenter_pending = bool(st.session_state.get("map_recenter_pending", False))
    if recenter_pending:
        st.session_state["map_uirevision_seed"] = int(st.session_state.get("map_uirevision_seed", 0)) + 1
    focus_code = preselected_code if (recenter_pending and preselected_code) else None
    uirev = f"map_anim_{level}_{int(st.session_state.get('map_uirevision_seed', 0))}"
    fig_anim = make_gender_animation_figure(
        time_df=time_df,
        level=level,
        years=years,
        focus_code=focus_code,
        map_events_df=map_events_df,
        uirevision_key=uirev,
    )
    map_state = st.plotly_chart(
        fig_anim,
        use_container_width=True,
        key=f"map_anim_{level}",
        on_select="rerun",
        selection_mode=("points",),
        config={"displaylogo": False, "responsive": True},
    )
    st.session_state["map_recenter_pending"] = False
    inject_map_autoplay_script(years=years, speed_ms=333)

    selected_map_code = get_selected_country_code(map_state)
    map_event_hint = get_selected_map_event_hint(map_state)
    if map_event_hint is not None:
        st.session_state["selected_event_map_hint"] = {
            "code": map_event_hint[0],
            "year": int(map_event_hint[1]),
            "title": str(map_event_hint[2]),
        }
    if selected_map_code and selected_map_code != st.session_state.get("selected_country_code"):
        st.session_state["selected_country_code"] = selected_map_code
        st.session_state["map_recenter_pending"] = True
        st.rerun()

    year = int(years[-1])
    country_df = time_df[time_df["Year"] == year].copy()
    if country_df.empty:
        st.info("Pas de données femmes/hommes sur la dernière année.")
        return

    st.divider()
    st.subheader("Contexte pays : événements marquants et corrélation avec l'éducation")
    st.caption("Sélectionne un pays (ou clique sur la carte), puis clique une pastille. La fresque charge en cache les événements pays + globaux.")

    default_code = st.session_state.get("selected_country_code")
    none_country_label = "Aucun pays sélectionné (vue globale)"
    country_entity_options = country_options["Entity"].tolist()
    select_options = [none_country_label] + country_entity_options
    default_entity = code_to_entity.get(default_code, none_country_label)
    selected_country = st.selectbox(
        "Pays pour annotations historiques",
        options=select_options,
        index=select_options.index(default_entity),
    )
    selected_code = None if selected_country == none_country_label else entity_to_code[selected_country]
    if selected_code != st.session_state.get("selected_country_code"):
        st.session_state["selected_country_code"] = selected_code
        st.session_state["map_recenter_pending"] = True
        st.rerun()
    st.session_state["selected_country_code"] = selected_code

    if selected_code:
        cycle_df = load_cycle_timeseries_df()
        country_cycles = cycle_df[cycle_df["Code"] == selected_code].copy().sort_values(["cycle", "Year"])
        macro_df = load_macro_country_df()
        macro_country = macro_df[macro_df["Code"] == selected_code].copy().sort_values("Year")
        if macro_df.empty:
            st.caption("Données macro externes indisponibles (réseau/API). Les courbes macro seront masquées.")
        country_cycles = country_cycles.merge(
            macro_country[["Year", "population", "population_millions"]],
            on="Year",
            how="left",
        )
        country_cycles["students_estimated_millions"] = (
            ((pd.to_numeric(country_cycles["female"], errors="coerce") + pd.to_numeric(country_cycles["male"], errors="coerce")) / 2.0)
            * pd.to_numeric(country_cycles["population"], errors="coerce")
            / 100.0
            / 1_000_000.0
        )

        metric_options = {
            "Disparité Femmes-Hommes (pp)": ("gap_f_m", "Disparité F-H (points de pourcentage)"),
            "Taux Femmes (%)": ("female", "Taux femmes (%)"),
            "Taux Hommes (%)": ("male", "Taux hommes (%)"),
            "Étudiants par cycle (estimation en millions)": (
                "students_estimated_millions",
                "Étudiants estimés par cycle (millions)",
            ),
        }
        m1, m2, m3 = st.columns([2, 3, 3])
        with m1:
            metric_choice = st.radio("Mesure des courbes", list(metric_options.keys()), index=0)
        with m2:
            selected_cycles = st.multiselect(
                "Courbes par cycle (cochable)",
                options=list(GENDER_METRICS.keys()),
                default=list(GENDER_METRICS.keys()),
            )
        with m3:
            selected_macro = st.multiselect(
                "Contexte macro (cochable)",
                options=["Population (millions)", "PIB (indice base100)", "Bonheur (indice base100)"],
                default=["Population (millions)", "PIB (indice base100)", "Bonheur (indice base100)"],
            )

        metric_col, metric_label = metric_options[metric_choice]

        valid_cycles = []
        for cycle_label in selected_cycles:
            part = country_cycles[country_cycles["cycle"] == cycle_label]
            vals = pd.to_numeric(part[metric_col], errors="coerce").dropna()
            if len(vals) >= 2 and vals.nunique() > 1:
                valid_cycles.append(cycle_label)

        reference_cycle = valid_cycles[0] if valid_cycles else None
        if not valid_cycles:
            st.info("Aucune courbe cycle exploitable pour la mesure choisie. Les pastilles sont masquées.")

        events_map = get_events_by_country_map()
        events_country = events_map.get(selected_code, pd.DataFrame()).copy()
        events_view = build_country_event_view(
            country_cycles,
            events_country,
            metric_col=metric_col,
            reference_cycle=reference_cycle,
            candidate_cycles=valid_cycles,
        )

        events_fig = make_country_events_figure(
            country_cycles=country_cycles,
            events_view=events_view,
            country_name=selected_country,
            level=level,
            metric_col=metric_col,
            metric_label=metric_label,
            selected_cycles=valid_cycles,
            macro_country=macro_country,
            selected_macro=selected_macro,
            show_event_markers=bool(valid_cycles and not events_view.empty),
        )
        events_state = st.plotly_chart(
            events_fig,
            use_container_width=True,
            key=f"events_{selected_code}_{level}_{metric_col}_{'-'.join(valid_cycles)}_{'-'.join(selected_macro)}",
            on_select="rerun",
            selection_mode=("points",),
            config={"displaylogo": False, "responsive": True},
        )

        if events_view.empty:
            st.info(
                "Aucun événement local/global exploitable pour ce pays ou aucune courbe de référence active."
            )
        else:
            event_state_key = f"selected_event_id::{selected_code}"
            event_payload_key = f"selected_event_payload::{selected_code}"
            event_curve_number = len(events_fig.data) - 1 if len(events_fig.data) > 0 else None
            clicked_event_id = get_selected_event_id(
                events_state,
                events_view=events_view,
                event_curve_number=event_curve_number,
            )
            valid_ids = set(pd.to_numeric(events_view["event_id"], errors="coerce").dropna().astype(int).tolist())
            if clicked_event_id is not None and clicked_event_id in valid_ids:
                st.session_state[event_state_key] = int(clicked_event_id)
                row_clicked = events_view[events_view["event_id"] == int(clicked_event_id)]
                if not row_clicked.empty:
                    rc = row_clicked.iloc[0]
                    st.session_state[event_payload_key] = {
                        "year": int(rc["year"]),
                        "title": str(rc["title"]),
                    }

            selected_event_id = st.session_state.get(event_state_key)
            map_hint = st.session_state.get("selected_event_map_hint")
            if clicked_event_id is None and isinstance(map_hint, dict) and map_hint.get("code") == selected_code:
                try:
                    hint_year = int(map_hint.get("year"))
                    hint_title = str(map_hint.get("title", "")).strip()
                    exact = events_view[
                        (pd.to_numeric(events_view["year"], errors="coerce").astype("Int64") == hint_year)
                        & (events_view["title"].astype(str).str.strip() == hint_title)
                    ]
                    if not exact.empty:
                        selected_event_id = int(exact.iloc[0]["event_id"])
                        st.session_state[event_state_key] = selected_event_id
                    else:
                        hint_df = events_view.copy()
                        hint_df["title_match"] = (
                            hint_df["title"].astype(str).str.strip().str.lower() == hint_title.lower()
                        )
                        hint_df["year_dist"] = (
                            pd.to_numeric(hint_df["year"], errors="coerce") - hint_year
                        ).abs()
                        hint_df = hint_df.sort_values(["title_match", "year_dist", "year"], ascending=[False, True, False])
                        if not hint_df.empty:
                            selected_event_id = int(hint_df.iloc[0]["event_id"])
                            st.session_state[event_state_key] = selected_event_id
                    if selected_event_id in valid_ids:
                        row_hint = events_view[events_view["event_id"] == int(selected_event_id)]
                        if not row_hint.empty:
                            rh = row_hint.iloc[0]
                            st.session_state[event_payload_key] = {
                                "year": int(rh["year"]),
                                "title": str(rh["title"]),
                            }
                except Exception:
                    pass
                finally:
                    st.session_state.pop("selected_event_map_hint", None)

            if selected_event_id is None or int(selected_event_id) not in valid_ids:
                payload = st.session_state.get(event_payload_key)
                if isinstance(payload, dict):
                    try:
                        py = int(payload.get("year"))
                        pt = str(payload.get("title", "")).strip()
                        prior = events_view[
                            (pd.to_numeric(events_view["year"], errors="coerce").astype("Int64") == py)
                            & (events_view["title"].astype(str).str.strip() == pt)
                        ]
                        if not prior.empty:
                            selected_event_id = int(prior.iloc[0]["event_id"])
                            st.session_state[event_state_key] = selected_event_id
                    except Exception:
                        pass

            if selected_event_id is None or int(selected_event_id) not in valid_ids:
                selected_event_id = int(events_view.iloc[0]["event_id"])
                st.session_state[event_state_key] = selected_event_id
                r0 = events_view.iloc[0]
                st.session_state[event_payload_key] = {"year": int(r0["year"]), "title": str(r0["title"])}

            event_row = events_view[events_view["event_id"] == selected_event_id]
            if event_row.empty:
                event_row = events_view.iloc[[0]]
                r0 = event_row.iloc[0]
                st.session_state[event_state_key] = int(r0["event_id"])
                st.session_state[event_payload_key] = {"year": int(r0["year"]), "title": str(r0["title"])}
            row = event_row.iloc[0]
            st.session_state[event_payload_key] = {"year": int(row["year"]), "title": str(row["title"])}

            def fmt_corr(value: Any) -> str:
                v = pd.to_numeric(pd.Series([value]), errors="coerce").iloc[0]
                if pd.isna(v):
                    return "<i>Pas de corrélation observée</i>"
                return f"{float(v):.2f}"

            st.markdown(
                f"""
<div class="helper-box">
<b>{int(row["year"])} - {row["title"]}</b><br>
<b>Type :</b> {row["event_type"]}<br>
<b>Résumé :</b> {row["summary"]}<br>
<b>Corrélation observée (3 ans après vs 3 ans avant) :</b><br>
Primaire : {fmt_corr(row["delta_primary_3y"])}<br>
Secondaire : {fmt_corr(row["delta_secondary_3y"])}<br>
Supérieur : {fmt_corr(row["delta_tertiary_3y"])}
</div>
""",
                unsafe_allow_html=True,
            )

            sources = parse_sources(str(row.get("source_titles", "")), str(row.get("links", "")))
            st.markdown("**Article(s) de l'événement sélectionné :**")
            if not sources:
                st.write("Aucun lien source enregistré pour cet événement.")
            else:
                for idx, (title_src, link) in enumerate(sources, start=1):
                    st.markdown(f"{idx}. [{title_src}]({link})")
    else:
        st.info("Aucun pays sélectionné pour la fresque détaillée. Clique un pays sur la carte ou choisis-le dans la liste.")

    st.subheader("Pays où l'écart Femmes/Hommes est le plus marqué")
    st.caption(f"Lecture ({year}) : navigue sur toute la liste des pays classés par écart absolu F-H.")
    ranked = country_df.sort_values("gap_abs", ascending=False).reset_index(drop=True)
    total_countries = len(ranked)
    min_window = 1 if total_countries < 5 else 5
    max_window = max(min_window, min(40, total_countries))
    window_size = st.slider(
        "Taille de la fenêtre (nb de pays visibles)",
        min_value=min_window,
        max_value=max_window,
        value=min(20, max_window),
        step=1,
    )
    max_start = max(1, total_countries - window_size + 1)
    start_idx = st.slider("Position dans le classement", min_value=1, max_value=max_start, value=1, step=1)
    top_gap = ranked.iloc[start_idx - 1 : start_idx - 1 + window_size].copy()
    top_gap = top_gap.sort_values("gap_f_m", ascending=False)

    fig_bar = go.Figure()
    fig_bar.add_trace(
        go.Bar(
            x=top_gap["Entity"],
            y=top_gap["female"],
            name="Femmes",
            marker_color=PALETTE["pink_female"],
        )
    )
    fig_bar.add_trace(
        go.Bar(
            x=top_gap["Entity"],
            y=top_gap["male"],
            name="Hommes",
            marker_color=PALETTE["blue_male"],
        )
    )
    fig_bar.update_layout(
        barmode="group",
        height=500,
        xaxis_title="Pays",
        yaxis_title="Valeur de l'indicateur",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="#f8f2e9",
        font=dict(color=PALETTE["brown"]),
    )
    st.plotly_chart(fig_bar, use_container_width=True)

    st.divider()
    st.subheader("Comparateur multi-indicateurs par pays")
    st.caption("Objectif : analyser l'évolution des indicateurs selon les périodes réelles disponibles pour les pays sélectionnés.")
    long_df = load_indicator_long_df()
    if long_df.empty:
        st.info("Aucune donnée multi-indicateur disponible.")
        return

    indicator_options = sorted(long_df["indicator"].unique().tolist())
    default_indicators = [x for x in ["learning_adjusted_years", "some_formal_education_pct", "out_of_school_female"] if x in indicator_options]
    selected_indicators = st.multiselect(
        "Indicateurs",
        options=indicator_options,
        default=default_indicators or indicator_options[:3],
        format_func=lambda x: INDICATOR_LABELS.get(x, x),
    )

    base_filtered = long_df[long_df["indicator"].isin(selected_indicators)].copy()
    if base_filtered.empty:
        st.info("Aucune donnée pour les indicateurs sélectionnés.")
        return

    country_rank = (
        base_filtered.groupby("Entity", as_index=False)["value"]
        .mean()
        .sort_values("value", ascending=False)
        .head(12)["Entity"]
        .tolist()
    )
    selected_countries = st.multiselect("Pays comparés", sorted(base_filtered["Entity"].unique().tolist()), default=country_rank)
    available = base_filtered[base_filtered["Entity"].isin(selected_countries)].copy()
    if available.empty:
        st.info("Aucune donnée pour ces pays.")
        return

    min_y, max_y = int(available["Year"].min()), int(available["Year"].max())
    default_start = max(min_y, max_y - 30)
    year_range = st.slider("Période (auto-ajustée aux données disponibles)", min_value=min_y, max_value=max_y, value=(default_start, max_y))

    filtered = available[
        (available["Year"] >= year_range[0])
        & (available["Year"] <= year_range[1])
    ].copy()

    if filtered.empty:
        st.info("Aucune donnée pour ces filtres.")
    else:
        filtered["Indicateur"] = filtered["indicator"].map(lambda x: INDICATOR_LABELS.get(x, x))
        fig_lines = px.line(
            filtered,
            x="Year",
            y="value",
            color="Entity",
            line_dash="Indicateur",
            title="Évolution temporelle des indicateurs sélectionnés",
            color_discrete_sequence=px.colors.sequential.Aggrnyl,
        )
        fig_lines.update_layout(
            height=520,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#f8f2e9",
            font=dict(color=PALETTE["brown"]),
            yaxis_title="Valeur",
            xaxis_title="Année",
            xaxis=dict(range=[year_range[0], year_range[1]]),
        )
        st.plotly_chart(fig_lines, use_container_width=True)

        st.dataframe(
            filtered[["Entity", "Code", "Year", "Indicateur", "value"]].sort_values(
                ["Entity", "Indicateur", "Year"]
            ),
            use_container_width=True,
            hide_index=True,
        )

def show_traffic_tab() -> None:
    st.header("Surveillance du trafic des données")
    st.markdown(
        """
<div class="helper-box">
Cette page montre si le pipeline "respire bien" :
volume de messages, vitesse des échanges, temps de réponse et retard de consommation.
</div>
""",
        unsafe_allow_html=True,
    )

    minutes = st.slider("Fenêtre d'analyse (minutes)", min_value=5, max_value=180, value=30, step=5, key="traffic_minutes")
    now = datetime.now(timezone.utc)
    start = now - timedelta(minutes=minutes)

    try:
        c1, c2, c3, c4 = st.columns(4)

        scrape_df = instant_to_frame(prom_query("max(jmx_scrape_error)"), ("job", "instance"))
        scrape_val = 0.0 if scrape_df.empty else float(scrape_df["value"].max())
        c1.metric(
            "Santé de la collecte métriques",
            f"{scrape_val:.0f}",
            help="Nombre d'erreurs de collecte Prometheus/JMX (objectif : 0).",
        )

        msg_df = instant_to_frame(
            prom_query('sum(kafka_server_brokertopicmetrics_oneminuterate{name="MessagesInPerSec"})'),
            ("topic",),
        )
        msg_val = 0.0 if msg_df.empty else float(msg_df["value"].sum())
        c2.metric(
            "Vitesse du flux entrant",
            f"{msg_val:.3f} msg/s",
            help="Combien de messages entrent chaque seconde dans Kafka.",
        )

        bytes_df = instant_to_frame(
            prom_query('sum(kafka_server_brokertopicmetrics_oneminuterate{name="BytesInPerSec"})'),
            ("topic",),
        )
        bytes_val = 0.0 if bytes_df.empty else float(bytes_df["value"].sum())
        c3.metric(
            "Charge réseau entrante",
            f"{bytes_val:,.0f} octets/s",
            help="Volume de données reçu par seconde (plus haut = plus de charge réseau).",
        )

        lat_df = instant_to_frame(
            prom_query('max(kafka_network_requestmetrics_95thpercentile{name="TotalTimeMs",request=~"Produce|FetchConsumer|FetchFollower"})'),
            ("request",),
        )
        lat_val = 0.0 if lat_df.empty else float(lat_df["value"].max())
        c4.metric(
            "Temps de réponse élevé (P95)",
            f"{lat_val:.2f} ms",
            help="P95 = 95% des requêtes sont plus rapides que cette valeur.",
        )

        st.divider()

        l1, l2 = st.columns(2)
        with l1:
            show_prom_timeseries(
                "Volume de messages (par topic)",
                'sum by (topic) (kafka_server_brokertopicmetrics_oneminuterate{name="MessagesInPerSec"})',
                ("topic",),
                start,
                now,
            )
        with l2:
            show_prom_timeseries(
                "Trafic réseau entrant/sortant (par topic)",
                'sum by (topic,name) (kafka_server_brokertopicmetrics_oneminuterate{name=~"BytesInPerSec|BytesOutPerSec"})',
                ("topic", "name"),
                start,
                now,
            )

        l3, l4 = st.columns(2)
        with l3:
            show_prom_timeseries(
                "Temps de réponse des échanges (P95)",
                'kafka_network_requestmetrics_95thpercentile{name="TotalTimeMs",request=~"Produce|FetchConsumer|FetchFollower"}',
                ("request",),
                start,
                now,
            )
        with l4:
            show_prom_timeseries(
                "Retard de lecture des consommateurs (lag)",
                'max by (topic, partition) (kafka_consumer_consumer_fetch_manager_metrics_records_lag_max{client_id=~"connect-cluster.*"})',
                ("topic", "partition"),
                start,
                now,
            )

        st.subheader("Top 20 partitions avec le plus de données stockées")
        top_size = instant_to_frame(
            prom_query('topk(20, kafka_log_log_value{name="Size"})'),
            ("topic", "partition"),
        )
        if top_size.empty:
            st.info("Aucune donnée de taille de partition disponible.")
        else:
            st.dataframe(top_size[["series", "value"]].sort_values("value", ascending=False), use_container_width=True, hide_index=True)

    except Exception as exc:
        st.error(f"Impossible de lire Prometheus: {exc}")
        st.info("Vérifie que Prometheus est actif sur http://localhost:9090 et que les cibles sont UP.")

    with st.expander("Glossaire rapide (termes simplifiés)"):
        st.markdown(
            """
- **Throughput** : débit de messages qui circulent.
- **Lag** : retard entre ce qui est produit et ce qui est consommé.
- **P95 latence** : temps de réponse où 95% des opérations sont plus rapides.
- **JMX/Prometheus** : outils qui mesurent l'état technique de la plateforme.
"""
        )


def main() -> None:
    st.set_page_config(
        page_title="Fresque de la disparité homme-femme dans l'éducation dans le monde",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    inject_theme()

    st.title("Fresque de la disparité homme-femme dans l'éducation dans le monde")

    admin_monitoring = render_monitoring_admin_login()
    if admin_monitoring:
        tab_data, tab_traffic = st.tabs(["Dataviz pays", "Surveillance trafic"])
        with tab_data:
            show_data_tab()
        with tab_traffic:
            show_traffic_tab()
    else:
        tab_data = st.tabs(["Dataviz pays"])[0]
        with tab_data:
            show_data_tab()

    st.caption("Références des données utilisées")
    render_sources_popover()

    st.divider()
    render_creator_identity(position="footer")
    st.caption("Soutien au créateur du projet - optionnel.")
    st.caption(f"Créateur : {CREATOR_NAME} - LinkedIn : {CREATOR_LINKEDIN}")
    don_left, don_center, don_right = st.columns([1, 2.8, 1])
    with don_center:
        components.html(
            """
<div id="donate-button-container" style="display:flex;justify-content:center;align-items:flex-start;padding:8px 0 16px 0;width:100%;">
  <div id="donate-host" style="width:min(100%, 720px);min-height:680px;display:flex;justify-content:center;align-items:flex-start;">
    <div id="donate-button"></div>
  </div>
</div>
<script src="https://www.paypalobjects.com/donate/sdk/donate-sdk.js" charset="UTF-8"></script>
<script>
PayPal.Donation.Button({
  env:'production',
  hosted_button_id:'V7WJJS7GDJGUC',
  image: {
    src:'https://www.paypalobjects.com/fr_FR/FR/i/btn/btn_donateCC_LG.gif',
    alt:'Bouton Faites un don avec PayPal',
    title:'PayPal - The safer, easier way to pay online!'
  }
}).render('#donate-button');
</script>
""",
            height=780,
            scrolling=True,
        )


if __name__ == "__main__":
    main()



