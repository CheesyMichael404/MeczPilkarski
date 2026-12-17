import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

st.set_page_config(
    page_title="Analiza KPI meczu: Polska - Szwecja (1:1)",
    page_icon="⚽",
    layout="wide"
)

@st.cache_data
def load_data(path: str = "zdarzenia z meczu.xlsx"):
    okienka = pd.read_excel(path, sheet_name="Arkusz2")
    typy = pd.read_excel(path, sheet_name="Arkusz3")
    strefy = pd.read_excel(path, sheet_name="Arkusz4")
    cele = pd.read_excel(path, sheet_name="Arkusz5")
    zdarzenia = pd.read_excel(path, sheet_name="Arkusz6")

    df = (
        zdarzenia
        .merge(okienka, on="id_okna", how="left")
        .merge(typy, on="id_typu", how="left")
        .merge(strefy, on="id_strefy", how="left")
    )
    return df, okienka, cele

df, okienka, cele = load_data()

# Sidebar – filtry interaktywne
st.sidebar.header("Filtry analizy")
polowy = st.sidebar.multiselect(
    "Połowa meczu",
    options=okienka["polowa"].unique().tolist(),
    default=okienka["polowa"].unique().tolist()
)
strefy_wybor = st.sidebar.multiselect(
    "Strefa boiska",
    options=df["strefa"].dropna().unique().tolist(),
    default=df["strefa"].dropna().unique().tolist()
)
wybrane_okna = st.sidebar.multiselect(
    "Okienka czasowe",
    options=okienka.sort_values("nr_okna")["okno_czasowe"].tolist(),
    default=okienka.sort_values("nr_okna")["okno_czasowe"].tolist()
)

df_filt = df[
    df["polowa"].isin(polowy)
    & df["strefa"].isin(strefy_wybor)
    & df["okno_czasowe"].isin(wybrane_okna)
]
okienka_filt = okienka[
    okienka["polowa"].isin(polowy)
    & okienka["okno_czasowe"].isin(wybrane_okna)
].sort_values("nr_okna")

# Nagłówek
st.title("Dashboard KPI meczu: Polska – Szwecja 1:1")
st.caption("Liga Narodów UEFA • 17.11.2026")

# Funkcja pomocnicza KPI (odpowiednik miar DAX)
def compute_kpis(data: pd.DataFrame, windows: pd.DataFrame):
    p = data[data["id_typu"] == "T01"]
    p_tot = p["liczba"].sum()
    p_cel = p[p["rezultat"] == "Celne"]["liczba"].sum()
    p_pct = (p_cel / p_tot * 100) if p_tot else 0.0

    pt = data[data["id_typu"] == "T03"]
    pt_tot = pt["liczba"].sum()
    pt_cel = pt[pt["rezultat"] == "Celne"]["liczba"].sum()
    pt_pct = (pt_cel / pt_tot * 100) if pt_tot else 0.0

    s = data[data["id_typu"] == "T05"]
    s_tot = s["liczba"].sum()
    s_cel = s[s["rezultat"].isin(["Celny", "Celny (Gol)"])]["liczba"].sum()
    s_pct = (s_cel / s_tot * 100) if s_tot else 0.0

    o = data[data["id_typu"] == "T12"]
    o_tot = o["liczba"].sum()
    o_ud = o[o["rezultat"] == "Udany"]["liczba"].sum()
    o_pct = (o_ud / o_tot * 100) if o_tot else 0.0

    sek_meczu = windows["sekundy_meczu"].sum()
    sek_pos = data["sekundy_posiadania"].sum()
    pos_pct = (sek_pos / sek_meczu * 100) if sek_meczu else 0.0

    return {
        "podania_pct": p_pct, "podania_str": f"{int(p_cel)}/{int(p_tot)}",
        "pt_pct": pt_pct, "pt_str": f"{int(pt_cel)}/{int(pt_tot)}",
        "strzaly_pct": s_pct, "strzaly_str": f"{int(s_cel)}/{int(s_tot)}",
        "odbiory_pct": o_pct, "odbiory_str": f"{int(o_ud)}/{int(o_tot)}",
        "pos_pct": pos_pct,
        "xG": data["xG"].sum(),
        "xGOT": data["xGOT"].sum(),
        "xGOT_przeciw": data["xGOT_przeciw"].sum(),
        "xA": data["xA"].sum(),
    }

kpi = compute_kpis(df_filt, okienka_filt)
targets = {row["id_celu"]: row["wartosc_docelowa"] * 100 for _, row in cele.iterrows()}

# Sekcja 1: Karty KPI
st.subheader("1. Kluczowe wskaźniki KPI vs cele modelu gry")
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Skuteczność podań", f"{kpi['podania_pct']:.1f}%", f"{kpi['podania_pct'] - targets['C01']:+.1f} p.p.")
c2.metric("Celność strzałów", f"{kpi['strzaly_pct']:.1f}%", f"{kpi['strzaly_pct'] - targets['C02']:+.1f} p.p.")
c3.metric("Skuteczność odbiorów", f"{kpi['odbiory_pct']:.1f}%", f"{kpi['odbiory_pct'] - targets['C03']:+.1f} p.p.")
c4.metric("Posiadanie piłki", f"{kpi['pos_pct']:.1f}%", f"{kpi['pos_pct'] - targets['C04']:+.1f} p.p.")
c5.metric("Podania w tercję ataku", f"{kpi['pt_pct']:.1f}%", f"{kpi['pt_pct'] - targets['C05']:+.1f} p.p.")

c6, c7, c8, c9 = st.columns(4)
c6, c7, c8, c9 = st.columns(4)
c6.metric("Oczekiwane gole (Polska)", f"{kpi['xG']:.2f}")
c7.metric("Oczekiwane gole ze strzałów celnych (Polska)", f"{kpi['xGOT']:.2f}")
c8.metric("Oczekiwane asysty (Polska)", f"{kpi['xA']:.2f}")
c9.metric("Oczekiwane gole ze strzałów celnych przeciwnika", f"{kpi['xGOT_przeciw']:.2f}")

st.divider()

# Sekcja 2: Dynamika w okienkach czasowych
st.subheader("2. Dynamika wskaźników w okienkach czasowych")

window_rows = []
for _, w in okienka_filt.iterrows():
    sub = df_filt[df_filt["id_okna"] == w["id_okna"]]
    p = sub[sub["id_typu"] == "T01"]
    p_tot = p["liczba"].sum()
    p_cel = p[p["rezultat"] == "Celne"]["liczba"].sum()
    p_pct = (p_cel / p_tot * 100) if p_tot else 0.0
    pos_pct = (sub["sekundy_posiadania"].sum() / w["sekundy_meczu"] * 100) if w["sekundy_meczu"] else 0.0
    window_rows.append({
        "Okno": w["okno_czasowe"],
        "Faza gry": w["faza_gry"],
        "Skuteczność podań %": round(p_pct, 1),
        "Posiadanie %": round(pos_pct, 1),
        "Oczekiwane gole (Polska)": round(sub["xG"].sum(), 2),
        "Oczekiwane gole ze strzałów celnych przeciwnika": round(sub["xGOT_przeciw"].sum(), 2),
    })

win_df = pd.DataFrame(window_rows)

if win_df.empty:
    st.warning("Brak danych dla wybranych filtrów. Zaznacz przynajmniej jedno okienko czasowe, połowę oraz strefę.")
else:
    col_l, col_r = st.columns(2)
    with col_l:
        fig_xg = go.Figure()
        fig_xg.add_trace(go.Bar(
            x=win_df["Okno"],
            y=win_df["Oczekiwane gole (Polska)"],
            name="Oczekiwane gole (Polska)",
            marker_color="#dc2626"
        ))
        fig_xg.add_trace(go.Bar(
            x=win_df["Okno"],
            y=win_df["Oczekiwane gole ze strzałów celnych przeciwnika"],
            name="Oczekiwane gole ze strzałów celnych przeciwnika (Szwecja)",
            marker_color="#2563eb"
        ))
        fig_xg.update_layout(
            title="Zagrożenie bramkowe w czasie (Oczekiwane gole vs strzały celne przeciwnika)",
            barmode="group",
            height=360
        )
        st.plotly_chart(fig_xg, use_container_width=True)
        
    with col_r:
        fig_pos = px.line(
            win_df, x="Okno", y=["Skuteczność podań %", "Posiadanie %"],
            markers=True, title="Skuteczność podań (%) i posiadanie piłki (%)"
        )
        fig_pos.add_hline(y=targets["C01"], line_dash="dash", line_color="gray", annotation_text="Cel podań (82%)")
        fig_pos.add_hline(y=targets["C04"], line_dash="dot", line_color="darkgray", annotation_text="Cel posiadania (45%)")
        fig_pos.update_layout(height=360)
        st.plotly_chart(fig_pos, use_container_width=True)

# Sekcja 3: Rozkład zdarzeń wg stref
st.subheader("3. Rozkład zdarzeń i tabeli szczegółowej")
strefa_agg = df_filt.groupby("strefa", as_index=False)["liczba"].sum()
fig_strefy = px.bar(strefa_agg, x="strefa", y="liczba", color="strefa", title="Liczba zdarzeń według strefy boiska")
st.plotly_chart(fig_strefy, use_container_width=True)

with st.expander("Podgląd przefiltrowanych danych źródłowych"):
    podglad_df = df_filt[[
        "okno_czasowe", "faza_gry", "minuta", "typ_zdarzenia", "strefa",
        "rezultat", "liczba", "xG", "xGOT", "xA", "xGOT_przeciw"
    ]].rename(columns={
        "okno_czasowe": "Okno czasowe",
        "faza_gry": "Faza gry",
        "minuta": "Minuta",
        "typ_zdarzenia": "Typ zdarzenia",
        "strefa": "Strefa boiska",
        "rezultat": "Rezultat",
        "liczba": "Liczba",
        "xG": "Oczekiwane gole",
        "xGOT": "Oczekiwane gole ze strzałów celnych",
        "xA": "Oczekiwane asysty",
        "xGOT_przeciw": "Oczekiwane gole ze strzałów celnych przeciwnika"
    })
    st.dataframe(podglad_df, use_container_width=True)

# Sekcja 4: Wnioski i rekomendacje
st.subheader("4. Wnioski i rekomendacje dla sztabu szkoleniowego")
st.markdown("""
* **Dobra kontrola tylko w wybranych fazach:** Polska przekroczyła cele podań (82%) i posiadania (45%) w oknie **0–11'** oraz **29–45+'** (85,3% podań, 52,0% posiadania, 0,68 oczekiwanych goli).
* **Krytyczny fragment po przerwie (46–58'):** W tym oknie nie oddano żadnego strzału (0,00 oczekiwanych goli), spadła skuteczność podań do **72,2%**, a Szwecja wygenerowała najwyższe zagrożenie w całym meczu (**0,68 oczekiwanych goli ze strzałów celnych przeciwnika**).
* **Niska efektywność finalizacji:** Przy wysokim łącznym poziomie **oczekiwanych goli (1,81)** zespół zanotował tylko **3 celne strzały na 10 prób (30%)** wobec celu 40% oraz **0,80 oczekiwanych goli ze strzałów celnych**.
* **Rekomendacja:** Poprawa wyjścia z pressingu w pierwszych 15 minutach po przerwie, większa liczba podań otwierających do tercji ataku w fazach niskiej obrony (`O2`, `O7`) oraz trening wykończenia akcji z pola karnego.
""")