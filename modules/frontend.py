import streamlit as st
import pandas as pd
from modules.frontend_shit import *
from modules.llm import get_market_analysis
from modules.frontend_helpers import *
import plotly.graph_objects as go


class Frontend:
    def __init__(self) -> None:
        st.set_page_config(page_title="Ranking giełdowy", layout="wide")

        self.page = st.empty()
        with open("data/disclaimer.html", "r", encoding="utf-8") as f:
            self.__disclaimer = f.read()

    def waiting_screen(self):
        self.page.markdown(
            FrontendHelpers.img_to_html("data/delord.gif", "ZASYSANIE DANYCH"),
            unsafe_allow_html=True,
        )
    
    def _init_state(self):
        if "show_disclaimer_video" not in st.session_state:
            st.session_state.show_disclaimer_video = True

        if "menu" not in st.session_state:
            st.session_state.menu = "Disclaimer"

    def _set_menu(self, menu_name):
        st.session_state.menu = menu_name


    def _render_sidebar(self):
        with st.sidebar:
            st.markdown("### Menu")

            st.button(
                "📈 Ranking 2026",
                key="nav_2026",
                use_container_width=True,
                type="primary" if st.session_state.menu == "Ranking 2026" else "secondary",
                on_click=self._set_menu,
                args=("Ranking 2026",),
            )

            st.button(
                "🏆 Ranking 2025",
                key="nav_2025",
                use_container_width=True,
                type="primary" if st.session_state.menu == "Ranking 2025" else "secondary",
                on_click=self._set_menu,
                args=("Ranking 2025",),
            )

            st.button(
                "📄 Disclaimer",
                key="nav_disclaimer",
                use_container_width=True,
                type="primary" if st.session_state.menu == "Disclaimer" else "secondary",
                on_click=self._set_menu,
                args=("Disclaimer",),
            )

        return st.session_state.menu

    def _show_video_dialog(self):
        @st.dialog("Disclaimer", width="large",dismissible=False)
        def show_video_dialog():
            st.video("data/other/disclaimer.mp4", format="video/mp4")
            if st.button("Zamknij"):
                st.session_state.show_disclaimer_video = False
                st.rerun()

        show_video_dialog()

    def _render_disclaimer_page(self):
        if st.session_state.show_disclaimer_video:
            self._show_video_dialog()

        st.image('data/aha.jpg', width="stretch")
        st.markdown(self.__disclaimer, unsafe_allow_html=True)

    def __render_ai_section(self, leader_row):
        st.subheader(f"👥 Analiza spółek lidera - {leader_row['Użytkownik']}")
        st.caption(
            "Poniższe informacje wygenerowała darmowa wersja Gemini - Nie traktuj ich jako rekomendacji ani porady inwestycyjnej bo model może gadać głupoty wyssane z palca."
        )

        mapping = [
            ("Polska", "Spółka Polska"),
            ("USA", "Spółka Usa"),
            ("Świat", "Spółka Świat"),
        ]
        cols = st.columns(3)

        for i, (label, col_name) in enumerate(mapping):
            ticker = leader_row[col_name]
            with cols[i]:
                st.write(f"**{label}:** {ticker}")
                st.info(get_market_analysis(ticker))

    def __render_2025(self, df, sp500):
        st.title("Ranking Giełdowy - 2025 - Wyniki końcowe")
        st.markdown(BAJKA_ZABAWA_GRA, unsafe_allow_html=True)

        st.subheader("SP500 Benchmark")
        st.dataframe(
            Styler.styler_2025(percent_column=["ytd_change"])(sp500),
            hide_index=True,
            width="content",
            column_config={"ytd_change": "Zmiana Procentowa"},
        )

        st.subheader("👥 Wybory Użytkowników")
        bench_2025 = sp500.at[0, "Zmiana procentowa"]
        styler_2025 = Styler.styler_2025(
            benchmark=bench_2025,
            color_column="Średnia",
            percent_column=[
                "Wynik spółka 1",
                "Wynik spółka 2",
                "Wynik spółka 3",
                "Średnia",
            ],
        )
        st.dataframe(styler_2025(df), width="stretch", height="auto")
        st.markdown(DISCLAIMER_CAPTION, unsafe_allow_html=True)

    def __render_ranking(self, df, sp500, day):
        st.subheader("SP500 Benchmark")
        bench_val = sp500[sp500["day"] == day]

        st.dataframe(
            Styler.styler_2025(percent_column=["ytd_change"])(bench_val),
            hide_index=True,
            width="content",
            column_config={"ytd_change": "Zmiana Procentowa"},
        )

        st.subheader("👥 Wybory Użytkowników")
        cols_to_show = [c for c in COLUMNS if c in df.columns]
        df_display = df[cols_to_show].copy()
        df_display["Miejsce"] = df_display["Miejsce"].astype(str)

        styled_df = df_display.style.apply(
            Styler.styler_2026, axis=1, sp500_df=sp500, day=day
        ).format(
            {c: "{:.2f}%" for c in df_display.select_dtypes("number").columns},
            precision=2,
        )

        st.dataframe(
            styled_df,
            height="auto",
            column_config=COLUMN_CONFIG,
            hide_index=True,
        )

    def __render_2026(self, df, sp500, day):
        st.title("Ranking Giełdowy - Paweł Delord Szabla 2026")
        st.markdown(BAJKA_ZABAWA_GRA, unsafe_allow_html=True)
        self.__render_ranking(df, sp500, day)
        self.__render_ai_section(df.iloc[0])
        st.markdown(DISABLE_TOOLBOX, unsafe_allow_html=True)
        st.markdown(DISCLAIMER_CAPTION, unsafe_allow_html=True)


    def _get_ranking_stats(self, df: pd.DataFrame, benchmark_value: float) -> dict:
        columns = {
            str(column).strip().casefold(): column
            for column in df.columns
        }

        stats = {}

        for label, column_name in [
            ("Średnia spółek", "Średnia spółki"),
            ("Średnia ważona", "średnia ważona"),
        ]:
            actual_column = columns.get(column_name.casefold())

            if actual_column is None:
                raise KeyError(
                    f"Brak kolumny '{column_name}'. "
                    f"Dostępne kolumny: {df.columns.tolist()}"
                )

            values = pd.to_numeric(
                df[actual_column]
                .astype(str)
                .str.replace("%", "", regex=False)
                .str.replace(",", ".", regex=False)
                .str.replace(r"\s+", "", regex=True),
                errors="coerce",
            ).dropna()

            stats[label] = {
                "above": int((values > benchmark_value).sum()),
                "below": int((values < benchmark_value).sum()),
                "average": float(values.mean()) if not values.empty else None,
            }

        return stats


    def _render_ranking_stats(
        self,
        sp500_stats: dict,
        sp500_value: float,
        nd100_stats: dict,
        nd100_value: float,
    ):
        st.subheader("Statystyki rankingu")

        st.caption(
            f"SP500: {sp500_value:.2f}% | "
            f"ND100: {nd100_value:.2f}%"
        )

        metric_cols = st.columns(2)

        for metric_col, metric_name in zip(
            metric_cols,
            sp500_stats.keys(),
        ):
            with metric_col:
                st.markdown(f"### {metric_name}")

                benchmark_cols = st.columns(2)

                for benchmark_col, name, stats in [
                    (benchmark_cols[0], "SP500", sp500_stats),
                    (benchmark_cols[1], "ND100", nd100_stats),
                ]:
                    with benchmark_col:
                        st.markdown(f"**{name}**")

                        metric_stats = stats[metric_name]

                        if metric_stats["average"] is None:
                            st.warning("Brak danych.")
                            continue

                        st.metric(
                            label=f"Powyżej {name}",
                            value=metric_stats["above"],
                        )

                        st.metric(
                            label=f"Poniżej {name}",
                            value=metric_stats["below"],
                        )

                # Średnia jest niezależna od benchmarku.
                average = sp500_stats[metric_name]["average"]

                if average is not None:
                    st.metric(
                        label="Średni wynik rankingu",
                        value=f"{average:.2f}%",
                    )

    def _render_ranking_histograms(self, df, sp500_value, nd100_value):
        import numpy as np
        import plotly.graph_objects as go

        LOW, HIGH, STEP = -50, 100, 5
        edges = np.arange(LOW, HIGH + STEP, STEP)
        centers = edges[:-1] + STEP / 2

        cols = st.columns(2)
        for col, (label, name) in zip(
            cols, [("Średnia spółek", "średnia spółki"), ("Średnia ważona", "średnia ważona")]
        ):
            actual = {str(c).strip().casefold(): c for c in df.columns}[name]
            values = pd.to_numeric(
                df[actual].astype(str).str.replace("%", "").str.replace(",", "."),
                errors="coerce",
            ).dropna()
            counts, _ = np.histogram(values.clip(LOW, HIGH - 1e-9), bins=edges)

            hist = pd.DataFrame({"start": edges[:-1], "end": edges[1:], "x": centers, "n": counts})

            fig = go.Figure()
            groups = [
                ("Poniżej S&P 500", "#d9534f", hist.end <= sp500_value),
                ("Przedział z S&P 500", "#f0ad4e", (hist.start <= sp500_value) & (sp500_value < hist.end)),
                ("Powyżej S&P 500", "#5cb85c", hist.start >= sp500_value),
            ]
            for gname, color, mask in groups:
                h = hist[mask]
                fig.add_bar(
                    x=h.x, y=h.n, name=gname, marker_color=color, width=STEP * 0.92,
                    hovertemplate="%{y}<extra></extra>",
                )

            ymax = max(hist.n.max(), 1) * 1.1
            for lname, val, color, dash in [
                (f"S&P 500: {sp500_value:.2f}%", sp500_value, "#1f4e9c", "solid"),
                (f"Nasdaq-100: {nd100_value:.2f}%", nd100_value, "#6f42c1", "dash"),
                (f"Mediana rankingu: {values.median():.2f}%", values.median(), "#444444", "dot"),
            ]:
                v = min(max(val, LOW), HIGH)
                fig.add_scatter(
                    x=[v, v], y=[0, ymax], mode="lines", name=lname,
                    line=dict(color=color, width=2.5, dash=dash),
                    hoverinfo="skip",
                )

            fig.update_layout(
                title=label, height=420, bargap=0.05, barmode="overlay",
                hovermode="closest",
                xaxis=dict(
                    title="Wynik (%)", range=[LOW, HIGH], dtick=10,
                    ticksuffix="%", showgrid=False,
                ),
                yaxis=dict(title="Liczba osób", range=[0, ymax]),
                legend=dict(orientation="h", yanchor="top", y=-0.25, x=0),
                margin=dict(t=50, b=10),
            )
            col.plotly_chart(fig, width="stretch")

        st.caption(
            "Jak czytać wykres: każdy słupek to przedział wyników o szerokości 5 punktów "
            "procentowych, a jego wysokość to liczba osób w tym przedziale. "
            "Kolor pokazuje położenie przedziału względem S&P 500: czerwony - poniżej, "
            "pomarańczowy - przedział zawierający wynik indeksu, zielony - powyżej. "
            "Skrajne słupki zbierają wyniki poniżej -45% i powyżej 95%. "
            "Linie pionowe oznaczają S&P 500, Nasdaq-100 i medianę rankingu."
        )

    def _render_2026_comparison_tab(self, ranking_all, sp500_all, nd100_all):
        ranking_all_prepared = prepare_ranking_all(ranking_all)

        available_days = get_available_days(ranking_all_prepared)

        if len(available_days) == 0:
            st.warning("Brak dostępnych danych rankingu.")
            return

        latest_day = max(
            available_days,
            key=lambda day: pd.Timestamp(day),
        )

        df_day = get_day_ranking(
            ranking_all_prepared,
            latest_day,
        )

        if df_day.empty:
            st.warning("Brak danych dla ostatniego dnia rankingu.")
            return

        st.caption(f"Stan na: {pd.Timestamp(latest_day):%Y-%m-%d}")

        self.__render_ranking(
            df_day,
            sp500_all,
            str(latest_day),
        )

        st.divider()

        latest_date = pd.Timestamp(latest_day).normalize()

        # Pobranie wyników obu benchmarków dla dnia rankingu.
        benchmark_results = {}

        for name, benchmark_df in [
            ("SP500", sp500_all),
            ("ND100", nd100_all),
        ]:
            benchmark_dates = pd.to_datetime(
                benchmark_df["day"],
                errors="coerce",
            ).dt.normalize()

            benchmark_values = pd.to_numeric(
                benchmark_df.loc[
                    benchmark_dates == latest_date,
                    "ytd_change",
                ],
                errors="coerce",
            ).dropna()

            if benchmark_values.empty:
                st.warning(
                    f"Brak wyniku {name} dla ostatniego dnia rankingu."
                )
            else:
                benchmark_results[name] = float(benchmark_values.iloc[0])

        if "SP500" in benchmark_results and "ND100" in benchmark_results:
            sp500_value = benchmark_results["SP500"]
            nd100_value = benchmark_results["ND100"]

            sp500_stats = self._get_ranking_stats(
                df_day,
                sp500_value,
            )

            nd100_stats = self._get_ranking_stats(
                df_day,
                nd100_value,
            )

            self._render_ranking_stats(
                sp500_stats=sp500_stats,
                sp500_value=sp500_value,
                nd100_stats=nd100_stats,
                nd100_value=nd100_value,
            )
            

        self._render_ranking_histograms(df_day, sp500_value, nd100_value)

        st.divider()

        available_users = get_available_users(ranking_all_prepared)
        streamers = get_streamers(ranking_all_prepared)

        selected_users = st.multiselect(
            "Wybierz osoby do porównania",
            options=available_users,
            default=streamers,
            max_selections=15,
        )

        df_chart = get_chart_df(
            ranking_all_prepared,
            selected_users,
        )

        fig = build_user_comparison_chart(df_chart, sp500_all)
        st.plotly_chart(fig, width="stretch")


    def run_frontend(
        self,
        ranking_2025,
        sp500_2025,
        ranking_2026,
        ranking_all,
        sp500_all,
        nd100_all
    ):
        self.page.empty()
        self._init_state()
        menu = self._render_sidebar()
        render_countdown_ticker()

        if menu == "Disclaimer":
            self._render_disclaimer_page()

        elif menu == "Ranking 2026":
            tab1, tab2 = st.tabs(["Ranking", "Porównania"])

            with tab1:
                self.__render_2026(
                    ranking_2026,
                    sp500_all,
                    sp500_all["day"].max(),
                )

            with tab2:
                self._render_2026_comparison_tab(ranking_all, sp500_all, nd100_all)

        elif menu == "Ranking 2025":
            self.__render_2025(ranking_2025, sp500_2025)