# ══════════════════════════════════════════════════════════════════════════════
#  JARVIC-X  ·  agents/finance_agent.py
#  Stocks, crypto, forex — via yfinance (no API key needed)
# ══════════════════════════════════════════════════════════════════════════════
from __future__ import annotations
from core.agent import BaseAgent

try:
    import yfinance as yf
    YF_AVAILABLE = True
except ImportError:
    YF_AVAILABLE = False


def _stock_price(ticker: str) -> str:
    if not YF_AVAILABLE:
        return "yfinance not installed. Run: pip install yfinance"
    try:
        t = yf.Ticker(ticker.upper())
        info = t.fast_info
        price = info.last_price
        prev  = info.previous_close
        change = price - prev
        pct    = (change / prev) * 100 if prev else 0
        arrow  = "▲" if change >= 0 else "▼"
        return (
            f"{ticker.upper()} — ${price:.2f} "
            f"{arrow} {change:+.2f} ({pct:+.2f}%)\n"
            f"  Day High : ${info.day_high:.2f}\n"
            f"  Day Low  : ${info.day_low:.2f}\n"
            f"  Volume   : {info.three_month_average_volume:,.0f} (3m avg)"
        )
    except Exception as e:
        return f"Stock lookup failed for '{ticker}': {e}"


def _crypto_price(symbol: str) -> str:
    """Crypto price via yfinance (e.g. BTC-USD, ETH-USD)."""
    if not symbol.upper().endswith("-USD"):
        symbol = symbol.upper() + "-USD"
    return _stock_price(symbol)


def _market_summary() -> str:
    """Quick overview of major indices and crypto."""
    items = {
        "S&P 500": "^GSPC",
        "NASDAQ":  "^IXIC",
        "DOW":     "^DJI",
        "Bitcoin": "BTC-USD",
        "Ethereum":"ETH-USD",
    }
    lines = []
    for name, ticker in items.items():
        if not YF_AVAILABLE:
            break
        try:
            t = yf.Ticker(ticker)
            info = t.fast_info
            price  = info.last_price
            prev   = info.previous_close
            change = price - prev
            pct    = (change / prev) * 100 if prev else 0
            arrow  = "▲" if change >= 0 else "▼"
            lines.append(f"  {name:<12} ${price:>12,.2f}  {arrow} {pct:+.2f}%")
        except Exception:
            lines.append(f"  {name:<12} N/A")
    if not YF_AVAILABLE:
        return "yfinance not installed."
    return "Market Summary:\n" + "\n".join(lines)


def _stock_history(ticker: str, period: str = "1mo") -> str:
    """Get recent price history."""
    if not YF_AVAILABLE:
        return "yfinance not installed."
    try:
        t = yf.Ticker(ticker.upper())
        hist = t.history(period=period)
        if hist.empty:
            return f"No history for {ticker}."
        lines = [f"{ticker.upper()} — last {period} closing prices:"]
        for date, row in hist.tail(10).iterrows():
            lines.append(f"  {str(date)[:10]}: ${row['Close']:.2f}")
        return "\n".join(lines)
    except Exception as e:
        return f"History lookup failed: {e}"


class FinanceAgent(BaseAgent):
    name = "FinanceAgent"
    description = "Real-time stocks, crypto, and market overview via yfinance (no API key needed)."

    def _register_tools(self):
        r = self.registry

        r.register("stock_price", _stock_price, "Get live stock price and daily change",
            parameters={"ticker": {"type": "string", "description": "e.g. AAPL, TSLA, MSFT"}},
            required=["ticker"])

        r.register("crypto_price", _crypto_price, "Get live cryptocurrency price",
            parameters={"symbol": {"type": "string", "description": "e.g. BTC, ETH, SOL"}},
            required=["symbol"])

        r.register("market_summary", _market_summary,
            "Get a quick overview of S&P 500, NASDAQ, DOW, Bitcoin, and Ethereum")

        r.register("stock_history", _stock_history,
            "Get recent price history for a stock or ETF",
            parameters={
                "ticker": {"type": "string",  "description": "Ticker symbol"},
                "period": {"type": "string",  "description": "e.g. 1d, 5d, 1mo, 3mo, 1y"},
            }, required=["ticker"])
