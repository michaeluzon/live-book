"""Live paper book: public end-of-day summary of a six-model futures paper book and Model 7.
Reads the nightly summary file published by the trading server. No open positions, entries or signals."""
import json, urllib.request
import pandas as pd, plotly.graph_objects as go, streamlit as st
from plotly.subplots import make_subplots

LIVE_URL = st.secrets.get("LIVE_URL", "https://pub-cdb6c2e0c4b54d69970d6dce7cc71ab2.r2.dev/live/site_live.json")
INK, TEAL, RUST, GREY = "#0f4c5c", "#0f766e", "#b9472f", "#8a969c"
st.set_page_config(page_title="Live paper book", page_icon=":material/show_chart:", layout="wide")

@st.cache_data(ttl=600)
def load(url):
    if url.startswith("http"):
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (live-book app)", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.loads(r.read().decode("utf-8"))
    return json.load(open(url, encoding="utf-8"))

def style(fig, h):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=10, b=10), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=GREY, size=13), showlegend=False)
    fig.update_xaxes(gridcolor="rgba(138,150,156,.18)"); fig.update_yaxes(gridcolor="rgba(138,150,156,.18)")
    return fig

st.title("Live paper book")
try:
    J = load(LIVE_URL)
except Exception as e:
    st.warning("Couldn't load the latest results just now. Refresh in a minute.")
    with st.expander("Details"):
        st.code(f"{type(e).__name__}: {e}")
    st.stop()

st.caption(f"As of the close on {J['asof']}. {J.get('label', '')}")
b = J.get("book") or {}
if not b.get("days"):
    st.info("No closed paper trades yet."); st.stop()

t = b["totals"]; ret = b["equity"] / b["start_equity"] - 1
c = st.columns(5)
c[0].metric("Paper equity", f"${b['equity']:,.0f}")
c[1].metric(f"Since {t['first_day']}", f"{ret:+.1%}")
c[2].metric("Deepest drawdown", f"{-t['max_dd']:.1%}")
c[3].metric("Closed trades", f"{t['trades']}")
c[4].metric("Win rate", "–" if t.get("win_rate") is None else f"{t['win_rate']:.0%}")

D = pd.DataFrame(b["days"]); D["d"] = pd.to_datetime(D.d)
st.subheader("Equity and drawdown")
fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[.72, .28], vertical_spacing=.04)
fig.add_scatter(x=D.d, y=D.equity, line=dict(color=INK, width=2.5), customdata=D[["pnl", "n"]], row=1, col=1,
                hovertemplate="%{x|%b %d}<br>equity $%{y:,.0f}<br>day %{customdata[0]:+,.0f} on %{customdata[1]} trades<extra></extra>")
fig.add_hline(y=b["start_equity"], line=dict(color=GREY, dash="dot", width=1), row=1, col=1)
fig.add_scatter(x=D.d, y=-100 * D.dd, fill="tozeroy", line=dict(color=RUST, width=1), fillcolor="rgba(185,71,47,.18)", row=2, col=1,
                hovertemplate="%{x|%b %d}<br>drawdown %{y:.1f}%<extra></extra>")
fig.update_yaxes(tickprefix="$", row=1, col=1); fig.update_yaxes(ticksuffix="%", row=2, col=1)
st.plotly_chart(style(fig, 440), width="stretch", config={"displayModeBar": False})

l, r = st.columns([1, 1])
with l:
    st.subheader("Monthly returns")
    M = pd.DataFrame(b["months"])
    fig = go.Figure(go.Bar(x=M.m, y=100 * M.ret, marker_color=[TEAL if v >= 0 else RUST for v in M.ret], customdata=M[["pnl", "n"]],
                           hovertemplate="%{x}<br>%{y:+.2f}%<br>%{customdata[0]:+,.0f} on %{customdata[1]} trades<extra></extra>"))
    fig.update_xaxes(type="category"); fig.update_yaxes(ticksuffix="%")
    st.plotly_chart(style(fig, 320), width="stretch", config={"displayModeBar": False})
with r:
    st.subheader("By model")
    T = pd.DataFrame(b["models"]).rename(columns={"model": "Model", "trades": "Trades", "win_rate": "Win rate", "mean_R": "Mean R", "net": "Net ($)"})
    st.dataframe(T[["Model", "Trades", "Win rate", "Mean R", "Net ($)"]], hide_index=True, width="stretch",
                 column_config={"Win rate": st.column_config.NumberColumn(format="percent"), "Mean R": st.column_config.NumberColumn(format="%+.2f"),
                                "Net ($)": st.column_config.NumberColumn(format="dollar")})

m7 = J.get("model7")
if m7 and m7.get("days"):
    st.subheader("Model 7 against the S&P 500")
    S = pd.DataFrame(m7["days"]); S["d"] = pd.to_datetime(S.d)
    view = st.radio("View", ["Growth of 100", "Drawdown"], horizontal=True, label_visibility="collapsed")
    fig = go.Figure()
    if view == "Growth of 100":
        fig.add_scatter(x=S.d, y=S.idx, name="Model 7", line=dict(color=TEAL, width=2.5))
        if "bidx" in S: fig.add_scatter(x=S.d, y=S.bidx, name="S&P 500", line=dict(color=GREY, width=1.5))
    else:
        fig.add_scatter(x=S.d, y=-100 * S.dd, name="Model 7", fill="tozeroy", line=dict(color=TEAL, width=1.5)); fig.update_yaxes(ticksuffix="%")
        if "bdd" in S: fig.add_scatter(x=S.d, y=-100 * S.bdd, name="S&P 500", line=dict(color=RUST, width=1.5))
    st.plotly_chart(style(fig, 400).update_layout(showlegend=True, legend=dict(orientation="h", y=-0.15)), width="stretch", config={"displayModeBar": False})

st.caption("Paper trading results, not live money. Closed trades only, published after each close; no open positions, entries or signals are shown. Models are numbered.")
