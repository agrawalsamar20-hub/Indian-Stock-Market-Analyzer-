"""
Indian Stock Market Analyser
Run with:  streamlit run app.py
Data source: Yahoo Finance through the free yfinance library (no API key needed).
"""

import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# ---------------------------------------------------------------
# 1. PAGE SETUP AND SMALL CSS
# ---------------------------------------------------------------
st.set_page_config(page_title="Indian Stock Market Analyser", page_icon="📈", layout="wide")

st.markdown(
    """
    <style>
    div[data-testid="stMetric"] {
        background-color: rgba(128, 128, 128, 0.08);
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 10px;
        padding: 12px 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------
# 2. PREDEFINED INDIAN STOCKS  (company name -> symbol without suffix)
#    The suffix (.NS for NSE or .BO for BSE) is added later.
# ---------------------------------------------------------------
STOCKS = {
    # Banking and Finance
    "Reliance Industries": "RELIANCE",
    "HDFC Bank": "HDFCBANK",
    "ICICI Bank": "ICICIBANK",
    "State Bank of India": "SBIN",
    "Axis Bank": "AXISBANK",
    "Kotak Mahindra Bank": "KOTAKBANK",
    "Bajaj Finance": "BAJFINANCE",
    "Bajaj Finserv": "BAJAJFINSV",
    "Bank of Baroda": "BANKBARODA",
    "IndusInd Bank": "INDUSINDBK",
    "SBI Life Insurance": "SBILIFE",
    # IT
    "Tata Consultancy Services": "TCS",
    "Infosys": "INFY",
    "Wipro": "WIPRO",
    "HCL Technologies": "HCLTECH",
    "Tech Mahindra": "TECHM",
    "LTIMindtree": "LTIM",
    # Automobile
    "Tata Motors": "TATAMOTORS",
    "Maruti Suzuki": "MARUTI",
    "Mahindra & Mahindra": "M&M",
    "Hero MotoCorp": "HEROMOTOCO",
    "Eicher Motors": "EICHERMOT",
    "Bajaj Auto": "BAJAJ-AUTO",
    # Energy and Infrastructure
    "ONGC": "ONGC",
    "NTPC": "NTPC",
    "Power Grid Corporation": "POWERGRID",
    "Adani Enterprises": "ADANIENT",
    "Adani Ports": "ADANIPORTS",
    "Larsen & Toubro": "LT",
    "Coal India": "COALINDIA",
    "Bharat Petroleum": "BPCL",
    # FMCG and Others
    "ITC": "ITC",
    "Hindustan Unilever": "HINDUNILVR",
    "Nestle India": "NESTLEIND",
    "Britannia Industries": "BRITANNIA",
    "Tata Steel": "TATASTEEL",
    "JSW Steel": "JSWSTEEL",
    "Hindalco": "HINDALCO",
    "Sun Pharma": "SUNPHARMA",
    "Dr. Reddy's Laboratories": "DRREDDY",
    "Cipla": "CIPLA",
    "Titan Company": "TITAN",
    "Bharti Airtel": "BHARTIARTL",
    "Asian Paints": "ASIANPAINT",
    "UltraTech Cement": "ULTRACEMCO",
    "Grasim Industries": "GRASIM",
}

SYMBOL_TO_NAME = {symbol: name for name, symbol in STOCKS.items()}

PERIODS = {"1 Month": "1mo", "3 Months": "3mo", "6 Months": "6mo", "1 Year": "1y", "5 Years": "5y"}

# Watchlist is kept in session state (lost when the app is closed).
if "watchlist" not in st.session_state:
    st.session_state.watchlist = []


# ---------------------------------------------------------------
# 3. HELPER FUNCTIONS
# ---------------------------------------------------------------
def make_ticker(symbol, exchange):
    """Add .NS (NSE) or .BO (BSE) to a symbol, unless the user already typed it."""
    symbol = symbol.strip().upper()
    if symbol.endswith(".NS") or symbol.endswith(".BO"):
        return symbol
    return symbol + (".NS" if exchange == "NSE" else ".BO")


@st.cache_data(ttl=600, show_spinner=False)
def get_history(ticker, period):
    """Download price history from Yahoo Finance. Returns an empty table on any error."""
    try:
        data = yf.Ticker(ticker).history(period=period)
        return data.dropna(subset=["Close"]) if not data.empty else data
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600, show_spinner=False)
def get_info(ticker):
    """Download basic company information. Returns an empty dict on any error."""
    try:
        return yf.Ticker(ticker).info or {}
    except Exception:
        return {}


def money(value):
    """Format a number as Indian rupees."""
    return f"₹{value:,.2f}"


def market_cap_text(value):
    """Convert market cap to Crore rupees (1 Crore = 10,000,000)."""
    if not value:
        return "Not available"
    return f"₹{value / 1e7:,.0f} Cr"


def calculate_rsi(close, window=14):
    """RSI = 100 - 100 / (1 + average gain / average loss) over the last 14 days."""
    change = close.diff()
    gain = change.clip(lower=0).rolling(window).mean()
    loss = (-change.clip(upper=0)).rolling(window).mean()
    return 100 - 100 / (1 + gain / loss)


def add_to_watchlist(ticker):
    """Button callback: add the current stock to the watchlist."""
    if ticker not in st.session_state.watchlist:
        st.session_state.watchlist.append(ticker)


# ---------------------------------------------------------------
# 4. SIDEBAR: CHOOSE A STOCK
# ---------------------------------------------------------------
st.sidebar.title("📈 Stock Selector")
exchange = st.sidebar.radio("Exchange", ["NSE", "BSE"], horizontal=True)
mode = st.sidebar.radio("Find a stock by", ["Dropdown", "Search", "Custom ticker"])

if mode == "Dropdown":
    chosen_name = st.sidebar.selectbox("Select company", list(STOCKS.keys()))
    symbol = STOCKS[chosen_name]

elif mode == "Search":
    query = st.sidebar.text_input("Type company name or ticker", placeholder="e.g. tata, infy").strip().lower()
    matches = [n for n, s in STOCKS.items() if query in n.lower() or query in s.lower()]
    if not query:
        st.info("Type a company name or ticker in the sidebar to search.")
        st.stop()
    if not matches:
        st.warning("No company in the list matches your search. Try 'Custom ticker' instead.")
        st.stop()
    chosen_name = st.sidebar.selectbox("Matching companies", matches)
    symbol = STOCKS[chosen_name]

else:
    symbol = st.sidebar.text_input("Enter NSE/BSE ticker", value="RELIANCE",
                                   help="Example: RELIANCE, TCS, or INFY.NS").strip()
    if not symbol:
        st.info("Enter a ticker in the sidebar.")
        st.stop()

ticker = make_ticker(symbol, exchange)
exchange_label = "NSE" if ticker.endswith(".NS") else "BSE"

st.sidebar.caption(f"Yahoo Finance ticker: *{ticker}*")

# ---------------------------------------------------------------
# 5. LOAD DATA AND VALIDATE THE TICKER
# ---------------------------------------------------------------
with st.spinner(f"Fetching data for {ticker} ..."):
    history_1y = get_history(ticker, "1y")
    info = get_info(ticker) if not history_1y.empty else {}

st.title("Indian Stock Market Analyser")

if history_1y.empty:
    st.error(
        f"Could not retrieve data for *{ticker}*. The ticker may be wrong, not listed on "
        f"{exchange_label}, renamed, or Yahoo Finance may be unreachable. "
        "Please check the spelling, try the other exchange, or try again later."
    )
    st.stop()

company_name = (info.get("longName") or info.get("shortName")
                or SYMBOL_TO_NAME.get(ticker.split(".")[0]) or ticker)

st.sidebar.button("⭐ Add to watchlist", on_click=add_to_watchlist, args=(ticker,))

# ---------------------------------------------------------------
# 6. DASHBOARD OVERVIEW (metric cards)
# ---------------------------------------------------------------
latest_price = history_1y["Close"].iloc[-1]
previous_close = history_1y["Close"].iloc[-2] if len(history_1y) > 1 else latest_price
price_change = latest_price - previous_close
percent_change = price_change / previous_close * 100
week52_high = history_1y["High"].max()
week52_low = history_1y["Low"].min()
last_date = history_1y.index[-1].strftime("%d %b %Y")

st.subheader(f"{company_name}  ({ticker})")

col1, col2, col3, col4, col5, col6 = st.columns(6)
col1.metric("Latest Price", money(latest_price))
col2.metric("Previous Close", money(previous_close))
col3.metric("Daily Change", money(abs(price_change)), f"{price_change:+,.2f}")
col4.metric("Daily % Change", f"{percent_change:+.2f}%", f"{percent_change:+.2f}%")
col5.metric("52-Week High", money(week52_high))
col6.metric("52-Week Low", money(week52_low))

st.caption(
    f"Latest data date: {last_date}. Source: Yahoo Finance via yfinance. "
    "Prices may be delayed and are the latest available data, not guaranteed real-time."
)

tab_chart, tab_tech, tab_compare, tab_company, tab_watch = st.tabs(
    ["📊 Price Chart", "🧮 Technical Analysis", "⚖️ Compare Stocks", "🏢 Company Info", "⭐ Watchlist"]
)

# ---------------------------------------------------------------
# 7. TAB: PRICE CHART
# ---------------------------------------------------------------
with tab_chart:
    left, right = st.columns([2, 1])
    period_name = left.selectbox("Time period", list(PERIODS.keys()), index=3, key="chart_period")
    show_volume = right.checkbox("Show trading volume", value=True)

    prices = get_history(ticker, PERIODS[period_name])
    if prices.empty:
        st.warning("No price data available for this period.")
    else:
        rows = 2 if show_volume else 1
        fig = make_subplots(rows=rows, cols=1, shared_xaxes=True,
                            row_heights=[0.7, 0.3] if show_volume else [1.0],
                            vertical_spacing=0.05)
        fig.add_trace(go.Scatter(x=prices.index, y=prices["Close"], name="Close price",
                                 line=dict(color="#1f77b4", width=2)), row=1, col=1)
        if show_volume:
            fig.add_trace(go.Bar(x=prices.index, y=prices["Volume"], name="Volume",
                                 marker_color="#9aa5b1"), row=2, col=1)
        fig.update_layout(height=520, hovermode="x unified", margin=dict(l=10, r=10, t=30, b=10))
        fig.update_yaxes(title_text="Price (₹)", row=1, col=1)
        st.plotly_chart(fig, use_container_width=True)

# ---------------------------------------------------------------
# 8. TAB: TECHNICAL ANALYSIS
# ---------------------------------------------------------------
with tab_tech:
    tech_period_name = st.selectbox("Time period", ["6 Months", "1 Year", "5 Years"], index=1, key="tech_period")
    tech = get_history(ticker, PERIODS[tech_period_name]).copy()

    if len(tech) < 50:
        st.warning("Not enough data to calculate the 50-day moving average.")
    else:
        tech["MA20"] = tech["Close"].rolling(20).mean()
        tech["MA50"] = tech["Close"].rolling(50).mean()
        tech["RSI"] = calculate_rsi(tech["Close"])

        # Price with moving averages
        fig_ma = go.Figure()
        fig_ma.add_trace(go.Scatter(x=tech.index, y=tech["Close"], name="Close", line=dict(color="#1f77b4")))
        fig_ma.add_trace(go.Scatter(x=tech.index, y=tech["MA20"], name="20-day MA", line=dict(color="orange")))
        fig_ma.add_trace(go.Scatter(x=tech.index, y=tech["MA50"], name="50-day MA", line=dict(color="green")))
        fig_ma.update_layout(title="Price with Moving Averages", height=400, hovermode="x unified",
                             yaxis_title="Price (₹)", margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_ma, use_container_width=True)

        # RSI chart
        fig_rsi = go.Figure()
        fig_rsi.add_trace(go.Scatter(x=tech.index, y=tech["RSI"], name="RSI", line=dict(color="purple")))
        fig_rsi.add_hline(y=70, line_dash="dash", line_color="red")
        fig_rsi.add_hline(y=30, line_dash="dash", line_color="green")
        fig_rsi.update_layout(title="Relative Strength Index (14 days)", height=300,
                              yaxis=dict(range=[0, 100]), margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_rsi, use_container_width=True)

        # Simple reading of the latest values
        last = tech.iloc[-1]
        trend = "above" if last["Close"] > last["MA50"] else "below"
        if last["RSI"] > 70:
            rsi_view = "overbought (price rose quickly, may cool down)"
        elif last["RSI"] < 30:
            rsi_view = "oversold (price fell quickly, may bounce back)"
        else:
            rsi_view = "in the normal range"
        st.info(f"*Latest reading:* price is {trend} its 50-day average. "
                f"RSI is {last['RSI']:.1f}, which is {rsi_view}.")

    with st.expander("What do these indicators mean?", expanded=True):
        st.markdown(
            """
            - *Moving Average (20-day / 50-day):* the average closing price of the last 20 or 50 days.
              It smooths daily ups and downs. Price above the average suggests an uptrend; below suggests a downtrend.
            - *RSI (Relative Strength Index):* a number from 0 to 100 showing how fast the price has moved recently.
              Above 70 is usually called overbought; below 30 is usually called oversold.

            These are learning tools, not investment advice.
            """
        )

# ---------------------------------------------------------------
# 9. TAB: COMPARE STOCKS
# ---------------------------------------------------------------
with tab_compare:
    default_picks = ["Tata Consultancy Services", "Infosys"]
    picks = st.multiselect("Choose up to 3 stocks", list(STOCKS.keys()), default=default_picks,
                           max_selections=3)
    compare_period_name = st.selectbox("Time period", list(PERIODS.keys()), index=3, key="compare_period")
    st.caption(f"Using {exchange} tickers from the sidebar selection.")

    fig_cmp = go.Figure()
    for pick in picks:
        pick_ticker = make_ticker(STOCKS[pick], exchange)
        data = get_history(pick_ticker, PERIODS[compare_period_name])
        if data.empty:
            st.warning(f"Data not available for {pick} ({pick_ticker}). Skipped.")
            continue
        # Percentage performance since the first day, so different prices can be compared fairly
        performance = (data["Close"] / data["Close"].iloc[0] - 1) * 100
        fig_cmp.add_trace(go.Scatter(x=data.index, y=performance, name=pick))

    if fig_cmp.data:
        fig_cmp.update_layout(title="Percentage Return Since Start of Period", height=480,
                              yaxis_title="Return (%)", hovermode="x unified",
                              margin=dict(l=10, r=10, t=50, b=10))
        st.plotly_chart(fig_cmp, use_container_width=True)
    elif picks:
        st.error("None of the selected stocks returned data.")
    else:
        st.info("Select at least one stock to compare.")

# ---------------------------------------------------------------
# 10. TAB: COMPANY INFORMATION
# ---------------------------------------------------------------
with tab_company:
    if not info:
        st.warning("Company information is not available for this stock right now.")
    else:
        website = info.get("website")
        details = {
            "Company name": company_name,
            "Sector": info.get("sector") or "Not available",
            "Industry": info.get("industry") or "Not available",
            "Exchange": info.get("fullExchangeName") or info.get("exchange") or exchange_label,
            "Market capitalisation": market_cap_text(info.get("marketCap")),
        }
        for label, value in details.items():
            st.markdown(f"*{label}:* {value}")
        st.markdown(f"*Website:* [{website}]({website})" if website else "*Website:* Not available")

        summary = info.get("longBusinessSummary")
        if summary:
            with st.expander("Business summary"):
                st.write(summary)

# ---------------------------------------------------------------
# 11. TAB: WATCHLIST
# ---------------------------------------------------------------
with tab_watch:
    st.caption("Your watchlist is stored only while the app is running. Add stocks using the sidebar button.")
    if not st.session_state.watchlist:
        st.info("Your watchlist is empty.")
    else:
        table_rows = []
        for item in st.session_state.watchlist:
            recent = get_history(item, "5d")
            if recent.empty:
                table_rows.append({"Ticker": item, "Price (₹)": "Unavailable", "Change %": "-"})
            else:
                now = recent["Close"].iloc[-1]
                before = recent["Close"].iloc[-2] if len(recent) > 1 else now
                table_rows.append({"Ticker": item, "Price (₹)": f"{now:,.2f}",
                                   "Change %": f"{(now - before) / before * 100:+.2f}%"})
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

        remove_choice = st.selectbox("Remove a stock", st.session_state.watchlist)
        if st.button("Remove from watchlist"):
            st.session_state.watchlist.remove(remove_choice)
            st.rerun()
