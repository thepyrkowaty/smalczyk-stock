import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit.components.v1 as components

def prepare_ranking_all(ranking_all: pd.DataFrame) -> pd.DataFrame:
    df = ranking_all.copy()
    df["Dzień"] = pd.to_datetime(df["Dzień"]).dt.date
    df = df.sort_values(["Użytkownik", "Dzień"])

    df["_sort"] = df["Miejsce"]
    df["_prev"] = df.groupby("Użytkownik")["_sort"].shift(1)
    df["_delta"] = df["_prev"] - df["_sort"]

    df["Miejsce"] = df.apply(
        lambda r: (
            str(int(r["_sort"])) if pd.isna(r["_delta"])
            else f'{int(r["_sort"])} (=)' if r["_delta"] == 0
            else f'{int(r["_sort"])} ({r["_delta"]:+.0f})'
        ),
        axis=1
    )
    return df


def get_available_days(ranking_all: pd.DataFrame) -> list:
    return sorted(ranking_all["Dzień"].dropna().unique(), reverse=True)


def get_day_ranking(ranking_all: pd.DataFrame, selected_day) -> pd.DataFrame:
    return (
        ranking_all[ranking_all["Dzień"] == selected_day]
        .sort_values("_sort")
        .drop(columns=["Dzień", "_sort", "_prev", "_delta"], errors="ignore")
    )


def get_available_users(ranking_all: pd.DataFrame) -> list:
    return sorted(ranking_all["Użytkownik"].dropna().unique())


def get_streamers(ranking_all: pd.DataFrame) -> list:
    return (
        ranking_all.loc[ranking_all["Czy Streamer"] == 1, "Użytkownik"]
        .dropna()
        .unique()
        .tolist()
    )


def get_chart_df(ranking_all: pd.DataFrame, selected_users: list[str]) -> pd.DataFrame:
    if not selected_users:
        return pd.DataFrame()

    return (
        ranking_all[ranking_all["Użytkownik"].isin(selected_users)]
        .sort_values(["Użytkownik", "Dzień"])
        .copy()
    )


def build_user_comparison_chart(df_chart: pd.DataFrame, sp500_all: pd.DataFrame) -> go.Figure:
    if not df_chart.empty:
        fig = px.line(
            df_chart,
            x="Dzień",
            y="Średnia Ważona",
            color="Użytkownik",
            title="Wyniki użytkowników w czasie"
        )

        fig.update_traces(
            mode="lines",
            line=dict(width=1.8),
            opacity=0.55,
            hovertemplate="Użytkownik: %{fullData.name}<br>Wynik: %{y:.2f}<extra></extra>",
            selector=lambda t: t.name != "S&P 500"
        )
    else:
        fig = go.Figure()

    fig.add_trace(
        go.Scatter(
            x=sp500_all["day"],
            y=sp500_all["ytd_change"],
            mode="lines",
            name="S&P 500",
            line=dict(color="black", width=3, dash="dash"),
            hovertemplate="S&P 500: %{y:.2f}<extra></extra>"
        )
    )

    fig.update_layout(
        showlegend=True,
        xaxis_title="Dzień",
        yaxis_title="Średnia Ważona",
        hovermode="closest",
        autosize=True,
        height=520,
        margin=dict(l=10, r=10, t=40, b=10),
        plot_bgcolor="white",
        paper_bgcolor="white",
        legend=dict(
            title="",
            orientation="v",
            y=0.5,
            yanchor="middle",
            x=1.01,
            xanchor="left"
        )
    )

    fig.update_xaxes(showgrid=True, gridcolor="rgba(0,0,0,0.06)")
    fig.update_yaxes(showgrid=True, gridcolor="rgba(0,0,0,0.06)")

    return fig


def render_countdown_ticker():
    html_code = """
    <style>
        html, body {
            margin: 0;
            padding: 0;
            background-color: transparent;
            font-family: 'Source Sans Pro', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
            overflow: hidden;
        }
        .ticker-wrap {
            width: 100%;
            background: linear-gradient(90deg, #e0f2fe, #bae6fd, #e0f2fe);
            color: #0369a1;
            padding: 8px 0;
            border-radius: 6px;
            box-shadow: 0 2px 6px rgba(0,0,0,0.08);
            border: 1px solid #7dd3fc;
            overflow: hidden;
            white-space: nowrap;
            box-sizing: border-box;
            position: relative;
        }
        .ticker {
            display: inline-block;
            white-space: nowrap;
            /* Animacja odbijania od krawędzi */
            animation: bounce 14s ease-in-out infinite alternate;
        }
        .ticker__item {
            display: inline-flex;
            align-items: center;
            font-size: 15px;
            font-weight: 700;
            color: #0c4a6e;
            letter-spacing: 0.3px;
            padding: 0 10px;
        }
        .highlight {
            color: #0284c7;
            font-size: 16px;
            font-weight: 800;
            padding: 0 6px;
            font-family: monospace;
        }
        .separator {
            margin: 0 15px;
            color: #38bdf8;
        }
        
        /* Kluczowe klatki realizujące efekt odbicia od brzegu okna */
        @keyframes bounce {
            0% {
                transform: translateX(0%);
            }
            100% {
                transform: translateX(calc(100vw - 100% - 30px));
            }
        }
        
        .ticker-wrap:hover .ticker {
            animation-play-state: paused;
        }
    </style>

    <div class="ticker-wrap">
        <div class="ticker">
            <div class="ticker__item">
                BAZAREK TRWA JUŻ: 
                <span id="elapsed" class="highlight">00d 00h 00m 00s</span>
                <span class="separator">•</span>
                DO KOŃCA BAZARKU ZOSTAŁO: 
                <span id="countdown" class="highlight">00d 00h 00m 00s</span>
            </div>
        </div>
    </div>

    <script>
        function updateTimers() {
            const now = new Date();
            const currentYear = now.getFullYear();
            
            // Czas od początku roku
            const startOfYear = new Date(currentYear, 0, 1, 0, 0, 0);
            const elapsedDiff = now - startOfYear;

            const elapsedDays = Math.floor(elapsedDiff / (1000 * 60 * 60 * 24));
            const elapsedHours = Math.floor((elapsedDiff / (1000 * 60 * 60)) % 24);
            const elapsedMinutes = Math.floor((elapsedDiff / 1000 / 60) % 60);
            const elapsedSeconds = Math.floor((elapsedDiff / 1000) % 60);

            const elapsedFormatted = `${elapsedDays}d ${elapsedHours.toString().padStart(2, '0')}h ${elapsedMinutes.toString().padStart(2, '0')}m ${elapsedSeconds.toString().padStart(2, '0')}s`;
            document.getElementById("elapsed").innerText = elapsedFormatted;

            // Czas do końca roku / bazarku
            const endOfYear = new Date(currentYear, 11, 31, 23, 59, 59);
            const remainingDiff = endOfYear - now;

            if (remainingDiff <= 0) {
                document.getElementById("countdown").innerText = "BAZAREK ZAMKNIĘTY!";
                return;
            }

            const days = Math.floor(remainingDiff / (1000 * 60 * 60 * 24));
            const hours = Math.floor((remainingDiff / (1000 * 60 * 60)) % 24);
            const minutes = Math.floor((remainingDiff / 1000 / 60) % 60);
            const seconds = Math.floor((remainingDiff / 1000) % 60);

            const remainingFormatted = `${days}d ${hours.toString().padStart(2, '0')}h ${minutes.toString().padStart(2, '0')}m ${seconds.toString().padStart(2, '0')}s`;
            document.getElementById("countdown").innerText = remainingFormatted;
        }

        setInterval(updateTimers, 1000);
        updateTimers();
    </script>
    """
    components.html(html_code, height=48)