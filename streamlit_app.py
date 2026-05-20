import os
from datetime import datetime

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv
from matplotlib.ticker import FuncFormatter, MaxNLocator

load_dotenv()

API_BASE_URL = os.getenv("API_BASE_URL")

FIELD_LABELS = {
    "registration_number": "Registreringsnummer",
    "status": "Status",
    "status_date": "Status dato",
    "vin": "VIN",
    "total_weight": "Totalvægt",
    "seats": "Sæder",
    "doors": "Døre",
    "make": "Mærke",
    "model": "Model",
    "variant": "Variant",
    "model_year": "Modelår",
    "color": "Farve",
    "fuel_type": "Brændstof",
    "syn": "Syn",
}


def format_status_date(value: str) -> str:
    if not value:
        return "-"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.strftime("%d-%m-%Y kl. %H:%M")
    except ValueError:
        return value


def fetch_car_data(nummerplade: str) -> dict:
    url = f"{API_BASE_URL}/api/bil/{nummerplade.strip()}"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.json()


def build_detail_rows(car_data: dict) -> list:
    rows = []
    for key, label in FIELD_LABELS.items():
        value = car_data.get(key)
        if key == "status_date":
            value = format_status_date(value or "")
        rows.append({"Felt": label, "Værdi": value})
    return rows


def create_transaction(car_data: dict, pris: float, handling: str) -> dict:
    now = datetime.now()
    return {
        "tidspunkt_iso": now.isoformat(),
        "dato": now.strftime("%d.%m.%Y"),
        "klokkeslæt": now.strftime("%H:%M:%S"),
        "tidspunkt": now.strftime("%d.%m.%Y kl. %H:%M"),
        "handling": handling,
        "registration_number": car_data.get("registration_number"),
        "mærke": car_data.get("make"),
        "model": car_data.get("model"),
        "model_display": car_data.get("model_display"),
        "brændstof": car_data.get("fuel_type"),
        "modelår": car_data.get("model_year"),
        "pris": float(pris),
    }


def to_dataframe(rows: list) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    return pd.DataFrame(rows)


def col_to_float(df: pd.DataFrame, col: str) -> pd.Series:
    return pd.to_numeric(df[col], errors="coerce").fillna(0.0)


def build_pretty_trade_table(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        return df

    cols = [
        "dato",
        "klokkeslæt",
        "registration_number",
        "model_display",
        "brændstof",
        "modelår",
        "pris",
    ]
    available_cols = [c for c in cols if c in df.columns]
    pretty = df[available_cols].copy()

    rename_map = {
        "dato": "Dato",
        "klokkeslæt": "Tid",
        "registration_number": "Reg.nr.",
        "model_display": "Bil",
        "brændstof": "Brændstof",
        "modelår": "Modelår",
        "pris": "Pris (DKK)",
    }
    pretty = pretty.rename(columns=rename_map)

    if "Pris (DKK)" in pretty.columns:
        pretty["Pris (DKK)"] = pd.to_numeric(pretty["Pris (DKK)"], errors="coerce").map(
            lambda x: f"{x:,.0f}".replace(",", ".") if pd.notna(x) else "-"
        )

    # ID skal starte fra 1.
    pretty.insert(0, "ID", np.arange(1, len(pretty) + 1))
    return pretty


def plot_price_over_time(ax, df: pd.DataFrame, title: str):
    if df.empty:
        return
    temp = df.copy()
    temp["tidspunkt_dt"] = pd.to_datetime(temp["tidspunkt_iso"], errors="coerce")
    temp = temp.sort_values("tidspunkt_dt")
    ax.plot(temp["tidspunkt_dt"], temp["pris"], marker="o")
    ax.set_title(title)
    ax.set_xlabel("Tidspunkt")
    ax.set_ylabel("Pris")
    ax.tick_params(axis="x", rotation=30)


def plot_fuel_distribution(ax, df: pd.DataFrame, title: str):
    if df.empty:
        return
    fuel_counts = df["brændstof"].fillna("Ukendt").value_counts()
    fuel_counts.plot(kind="bar", ax=ax)
    ax.set_title(title)
    ax.set_xlabel("Brændstof")
    ax.set_ylabel("Antal")
    ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: str(int(x)) if x >= 0 else ""))

    for bar in ax.patches:
        height = int(round(bar.get_height()))
        ax.annotate(
            f"{height}",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
        )


if "car_data" not in st.session_state:
    st.session_state.car_data = None
if "last_plate" not in st.session_state:
    st.session_state.last_plate = ""
if "page" not in st.session_state:
    st.session_state.page = "Søg bil"
if "next_page" not in st.session_state:
    st.session_state.next_page = None
if "bought_cars" not in st.session_state:
    try:
        st.session_state.bought_cars = requests.get(
            f"{API_BASE_URL}/api/cars/bought_cars", timeout=5
        ).json()
    except Exception:
        st.session_state.bought_cars = []
if "sold_cars" not in st.session_state:
    try:
        st.session_state.sold_cars = requests.get(
            f"{API_BASE_URL}/api/cars/sold_cars", timeout=5
        ).json()
    except Exception:
        st.session_state.sold_cars = []
if "stock_cars" not in st.session_state:
    try:
        st.session_state.stock_cars = requests.get(
            f"{API_BASE_URL}/api/cars/stock_cars", timeout=5
        ).json()
    except Exception:
        st.session_state.stock_cars = []

# Defer page change to a fresh rerun before the widget is instantiated.
if st.session_state.next_page:
    st.session_state.page = st.session_state.next_page
    st.session_state.next_page = None

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Vælg side",
    ["Søg bil", "Bil info", "Købte biler", "Biler på lager", "Solgte biler", "Statistik"],
    key="page",
)

if page == "Søg bil":
    st.title("Bil Data")
    nummerplade = st.text_input("Bilens nummerplade?", value=st.session_state.last_plate)

    if st.button("Hent bildata"):
        if not nummerplade.strip():
            st.error("Indtast en nummerplade.")
        else:
            try:
                data = fetch_car_data(nummerplade)
                st.session_state.car_data = data
                st.session_state.last_plate = nummerplade.strip()
                st.success("Bildata hentet. Gå til siden 'Bil info'.")
                st.session_state.next_page = "Bil info"
                st.rerun()
            except requests.HTTPError as e:
                detail = "Ukendt backend fejl"
                if e.response is not None:
                    try:
                        detail = e.response.json().get("detail") or detail
                    except ValueError:
                        detail = e.response.text or detail
                st.error(f"Backend fejl: {detail}")
            except requests.RequestException as e:
                st.error(f"Fejl ved kald til backend: {e}")

elif page == "Bil info":
    st.title("Bil info")
    car_data = st.session_state.car_data

    if not car_data:
        st.info("Ingen bildata endnu. Gå til 'Søg bil' og hent data først.")
    else:
        st.subheader("Oversigt")
        c1, c2, c3 = st.columns(3)
        c1.metric("Reg.nr.", car_data.get("registration_number", "-"))
        c2.metric(
            "Mærke/Model",
            car_data.get("model_display")
            or f"{car_data.get('make', '-')} {car_data.get('model', '-')}",
        )
        c3.metric("Brændstof", car_data.get("fuel_type", "-"))

        st.subheader("Detaljer")
        st.table(build_detail_rows(car_data))

        st.subheader("Handel")
        pris = st.number_input("Sæt pris (DKK)", min_value=0.0, step=1000.0, format="%.2f")
        col_buy, col_sell = st.columns(2)

        with col_buy:
            if st.button("Køb bil", width="stretch"):
                transaction = create_transaction(car_data, pris, "køb")
                result = requests.post(
                    f"{API_BASE_URL}/api/cars/buy", json=transaction, timeout=10
                ).json()
                transaction["_db_id"] = result["bought_id"]
                stock_entry = transaction.copy()
                stock_entry["_db_id"] = result["stock_id"]
                st.session_state.bought_cars.append(transaction)
                st.session_state.stock_cars.append(stock_entry)
                st.session_state.next_page = "Biler på lager"
                st.rerun()

        with col_sell:
            if st.button("Sælg bil", width="stretch"):
                transaction = create_transaction(car_data, pris, "salg")
                result = requests.post(
                    f"{API_BASE_URL}/api/cars/sell-direct", json=transaction, timeout=10
                ).json()
                transaction["_db_id"] = result["sold_id"]
                st.session_state.sold_cars.append(transaction)
                st.session_state.next_page = "Solgte biler"
                st.rerun()

elif page == "Købte biler":
    st.title("Købte biler")
    bought_df = to_dataframe(st.session_state.bought_cars)

    if bought_df.empty:
        st.info("Ingen købte biler endnu.")
    else:
        st.dataframe(build_pretty_trade_table(bought_df), width="stretch", hide_index=True)

elif page == "Biler på lager":
    st.title("Biler på lager")
    stock = st.session_state.stock_cars

    if not stock:
        st.info("Ingen biler på lager endnu. Køb en bil under 'Bil info'.")
    else:
        stock_df = to_dataframe(stock)
        st.dataframe(build_pretty_trade_table(stock_df), width="stretch", hide_index=True)

        st.divider()
        st.subheader("Sælg en bil fra lager")

        car_options = {
            f"{i + 1}. {c.get('model_display', 'Ukendt')} – {c.get('registration_number', '?')}": i
            for i, c in enumerate(stock)
        }

        selected_label = st.selectbox("Vælg bil at sælge", list(car_options.keys()))
        selected_idx = car_options[selected_label]
        selected_car = stock[selected_idx]

        col_info1, col_info2, col_info3 = st.columns(3)
        col_info1.info(f"**Reg.nr.:** {selected_car.get('registration_number', '-')}")
        col_info2.info(f"**Købt for:** {selected_car.get('pris', 0):,.0f} DKK".replace(",", "."))
        col_info3.info(f"**Brændstof:** {selected_car.get('brændstof', '-')}")

        salgspris = st.number_input(
            "Salgspris (DKK)", min_value=0.0, step=1000.0, format="%.2f", key="salgspris_input"
        )

        if st.button("Bekræft salg", width="stretch", type="primary"):
            salg = create_transaction(
                {
                    "registration_number": selected_car.get("registration_number"),
                    "make": selected_car.get("mærke"),
                    "model": selected_car.get("model"),
                    "model_display": selected_car.get("model_display"),
                    "fuel_type": selected_car.get("brændstof"),
                    "model_year": selected_car.get("modelår"),
                },
                salgspris,
                "salg",
            )
            stock_db_id = selected_car.get("_db_id", 0)
            result = requests.post(
                f"{API_BASE_URL}/api/cars/sell-from-stock/{stock_db_id}", json=salg, timeout=10
            ).json()
            salg["_db_id"] = result["sold_id"]
            st.session_state.sold_cars.append(salg)
            st.session_state.stock_cars.pop(selected_idx)
            st.session_state.next_page = "Solgte biler"
            st.rerun()

elif page == "Solgte biler":
    st.title("Solgte biler")
    sold_df = to_dataframe(st.session_state.sold_cars)

    if sold_df.empty:
        st.info("Ingen solgte biler endnu.")
    else:
        st.dataframe(build_pretty_trade_table(sold_df), width="stretch", hide_index=True)

elif page == "Statistik":
    st.title("Statistik")

    bought_df = to_dataframe(st.session_state.bought_cars)
    sold_df = to_dataframe(st.session_state.sold_cars)
    stock_df = to_dataframe(st.session_state.stock_cars)

    total_bought = len(bought_df)
    total_sold = len(sold_df)
    total_stock = len(stock_df)

    def stat_card(label: str, value, unit: str = "", color: str = "#ffffff") -> str:
        return (
            f"<div style='background:#1e1e2e;border-radius:10px;padding:16px 18px;text-align:center;'>"
            f"<div style='font-size:0.8rem;color:#a0a0b0;margin-bottom:4px;'>{label}</div>"
            f"<div style='font-size:1.35rem;font-weight:700;color:{color};white-space:nowrap;'>{value}{(' ' + unit) if unit else ''}</div>"
            f"</div>"
        )

    def fmt(v: float) -> str:
        return f"{v:,.0f}".replace(",", ".")

    # --- Øverste overblik: 5 nøgletal ---
    stock_value = float(col_to_float(stock_df, "pris").sum()) if not stock_df.empty else 0.0
    sold_revenue = float(col_to_float(sold_df, "pris").sum()) if not sold_df.empty else 0.0
    bought_cost = float(col_to_float(bought_df, "pris").sum()) if not bought_df.empty else 0.0

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.markdown(stat_card("Købt", total_bought, "biler"), unsafe_allow_html=True)
    k2.markdown(stat_card("Solgt", total_sold, "biler"), unsafe_allow_html=True)
    k3.markdown(stat_card("På lager", total_stock, "biler", "#4fc3f7"), unsafe_allow_html=True)
    k4.markdown(stat_card("Lagerværdi", fmt(stock_value), "DKK", "#4fc3f7"), unsafe_allow_html=True)
    k5.markdown(
        stat_card("Salgsindtægt", fmt(sold_revenue), "DKK", "#81c784"), unsafe_allow_html=True
    )
    st.write("")

    if total_bought == 0 and total_sold == 0:
        st.info("Ingen handelsdata endnu. Registrer køb/salg under 'Bil info'.")
    else:
        # --- Graf 1: Køb vs. salg over tid ---
        st.subheader("Køb og salg over tid")
        fig1, ax1 = plt.subplots(figsize=(12, 4))
        if not bought_df.empty:
            b = bought_df.copy()
            b["dt"] = pd.to_datetime(b["dato"], format="%d.%m.%Y", errors="coerce")
            b = b.sort_values("dt")
            b["n"] = range(1, len(b) + 1)
            ax1.step(
                b["dt"],
                b["n"],
                where="post",
                label="Købt",
                color="#4fc3f7",
                linewidth=2,
                marker="o",
            )
        if not sold_df.empty:
            s = sold_df.copy()
            s["dt"] = pd.to_datetime(s["dato"], format="%d.%m.%Y", errors="coerce")
            s = s.sort_values("dt")
            s["n"] = range(1, len(s) + 1)
            ax1.step(
                s["dt"],
                s["n"],
                where="post",
                label="Solgt",
                color="#81c784",
                linewidth=2,
                marker="o",
            )
        ax1.set_xlabel("Dato")
        ax1.set_ylabel("Antal (akkumuleret)")
        ax1.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax1.tick_params(axis="x", rotation=30)
        ax1.legend()
        ax1.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig1)

        # --- Graf 2: Lagerudvikling ---
        st.subheader("Lagerudvikling over tid")
        fig2, ax2 = plt.subplots(figsize=(12, 4))
        if not stock_df.empty:
            t = stock_df.copy()
            t["dt"] = pd.to_datetime(t["dato"], format="%d.%m.%Y", errors="coerce")
            t = t.sort_values("dt")
            t["n"] = range(1, len(t) + 1)
            ax2.step(t["dt"], t["n"], where="post", marker="o", color="#4fc3f7", linewidth=2)
            for _, row in t.iterrows():
                ax2.annotate(
                    str(row.get("registration_number", "")),
                    (row["dt"], row["n"]),
                    textcoords="offset points",
                    xytext=(0, 10),
                    ha="center",
                    fontsize=8,
                )
            ax2.set_xlabel("Dato for køb")
            ax2.set_ylabel("Antal biler på lager")
            ax2.yaxis.set_major_locator(MaxNLocator(integer=True))
            ax2.tick_params(axis="x", rotation=30)
            ax2.grid(axis="y", alpha=0.3)
        else:
            ax2.text(
                0.5,
                0.5,
                "Ingen biler på lager",
                ha="center",
                va="center",
                transform=ax2.transAxes,
                fontsize=13,
            )
        plt.tight_layout()
        st.pyplot(fig2)

        # --- Graf 3: Prisfordeling ---
        st.subheader("Prisfordeling – køb og salg")
        fig3, ax3 = plt.subplots(figsize=(12, 4))
        if not bought_df.empty:
            ax3.hist(
                col_to_float(bought_df, "pris"), bins=8, alpha=0.6, label="Købt", color="#4fc3f7"
            )
        if not sold_df.empty:
            ax3.hist(
                col_to_float(sold_df, "pris"), bins=8, alpha=0.6, label="Solgt", color="#81c784"
            )
        ax3.set_xlabel("Pris (DKK)")
        ax3.set_ylabel("Antal")
        ax3.yaxis.set_major_locator(MaxNLocator(integer=True))
        ax3.tick_params(axis="x", rotation=30)
        ax3.legend()
        ax3.grid(axis="y", alpha=0.3)
        plt.tight_layout()
        st.pyplot(fig3)

        # --- Prisnøgletal ---
        st.write("")
        all_prices = (
            col_to_float(pd.concat([bought_df, sold_df], ignore_index=True), "pris").to_numpy()
            if (not bought_df.empty or not sold_df.empty)
            else []
        )
        if len(all_prices):
            p1, p2, p3, p4 = st.columns(4)
            p1.markdown(
                stat_card("Gns. pris", fmt(float(np.mean(all_prices))), "DKK"),
                unsafe_allow_html=True,
            )
            p2.markdown(
                stat_card("Median pris", fmt(float(np.median(all_prices))), "DKK"),
                unsafe_allow_html=True,
            )
            p3.markdown(
                stat_card("Laveste pris", fmt(float(np.min(all_prices))), "DKK"),
                unsafe_allow_html=True,
            )
            p4.markdown(
                stat_card("Højeste pris", fmt(float(np.max(all_prices))), "DKK"),
                unsafe_allow_html=True,
            )
            st.write("")

        st.divider()
        st.subheader("AI-analyse")
        if st.button("Generér AI-analyse", width="stretch"):
            with st.spinner("Analyserer handelsdata..."):
                try:
                    _all_prices = (
                        col_to_float(
                            pd.concat([bought_df, sold_df], ignore_index=True), "pris"
                        ).to_numpy()
                        if (not bought_df.empty or not sold_df.empty)
                        else []
                    )
                    _stats = {
                        "avg": float(np.mean(_all_prices)) if len(_all_prices) else 0,
                        "median": float(np.median(_all_prices)) if len(_all_prices) else 0,
                        "min": float(np.min(_all_prices)) if len(_all_prices) else 0,
                        "max": float(np.max(_all_prices)) if len(_all_prices) else 0,
                        "stock_value": float(col_to_float(stock_df, "pris").sum())
                        if not stock_df.empty
                        else 0,
                        "sold_revenue": float(col_to_float(sold_df, "pris").sum())
                        if not sold_df.empty
                        else 0,
                    }
                    resp = requests.post(
                        f"{API_BASE_URL}/api/ai/analyse",
                        json={
                            "bought_cars": st.session_state.bought_cars,
                            "sold_cars": st.session_state.sold_cars,
                            "stock_cars": st.session_state.stock_cars,
                            "stats": _stats,
                        },
                        timeout=30,
                    )
                    resp.raise_for_status()
                    analyse_text = resp.json().get("analyse", "")
                    st.session_state["ai_analyse"] = analyse_text
                except requests.HTTPError as e:
                    detail = "Ukendt fejl"
                    if e.response is not None:
                        try:
                            detail = e.response.json().get("detail") or detail
                        except ValueError:
                            detail = e.response.text or detail
                    st.error(f"AI fejl: {detail}")
                except requests.RequestException as e:
                    st.error(f"Kunne ikke kontakte backend: {e}")

        if st.session_state.get("ai_analyse"):
            st.markdown(st.session_state["ai_analyse"])
