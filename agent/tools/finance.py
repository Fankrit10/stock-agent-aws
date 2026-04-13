"""Finance tools using yfinance API."""
import yfinance as yf
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)

def retrieve_realtime_stock_price(ticker: str) -> Dict[str, Any]:
    """
    Retrieve real-time stock price for a given ticker.
    
    Args:
        ticker: Stock ticker symbol (e.g., 'AMZN', 'AAPL')
        
    Returns:
        Dictionary with current price and related information
    """
    try:
        stock = yf.Ticker(ticker)
        info = stock.info
        
        # Get current price
        current_price = info.get('currentPrice') or info.get('regularMarketPrice')
        
        if not current_price:
            return {
                "error": f"Could not retrieve price for {ticker}",
                "ticker": ticker
            }
        
        result = {
            "ticker": ticker,
            "current_price": current_price,
            "currency": info.get('currency', 'USD'),
            "market_cap": info.get('marketCap'),
            "volume": info.get('volume'),
            "day_high": info.get('dayHigh'),
            "day_low": info.get('dayLow'),
            "previous_close": info.get('previousClose'),
            "change": None,
            "change_percent": None,
            "timestamp": datetime.now().isoformat()
        }
        
        # Calculate change
        if result['previous_close']:
            result['change'] = current_price - result['previous_close']
            result['change_percent'] = (result['change'] / result['previous_close']) * 100
        
        logger.info(f"Retrieved real-time price for {ticker}: ${current_price}")
        return result
        
    except Exception as e:
        logger.error(f"Error retrieving real-time price for {ticker}: {e}")
        return {
            "error": str(e),
            "ticker": ticker
        }

def retrieve_historical_stock_price(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: str = "1mo"
) -> Dict[str, Any]:
    """
    Retrieve historical stock prices for a given ticker.
    
    Args:
        ticker: Stock ticker symbol (e.g., 'AMZN', 'AAPL')
        start_date: Start date in YYYY-MM-DD format (optional)
        end_date: End date in YYYY-MM-DD format (optional)
        period: Period to retrieve if dates not specified (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max)
        
    Returns:
        Dictionary with historical price data
    """
    try:
        stock = yf.Ticker(ticker)
        
        # Download historical data
        if start_date and end_date:
            hist = stock.history(start=start_date, end=end_date)
        else:
            hist = stock.history(period=period)
        
        if hist.empty:
            return {
                "error": f"No historical data found for {ticker}",
                "ticker": ticker
            }
        
        # Convert to dict format
        prices = []
        for date, row in hist.iterrows():
            prices.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": float(row['Open']),
                "high": float(row['High']),
                "low": float(row['Low']),
                "close": float(row['Close']),
                "volume": int(row['Volume'])
            })
        
        # Calculate statistics
        closes = [p['close'] for p in prices]
        result = {
            "ticker": ticker,
            "period": period if not start_date else f"{start_date} to {end_date}",
            "data_points": len(prices),
            "prices": prices,
            "statistics": {
                "min": min(closes),
                "max": max(closes),
                "avg": sum(closes) / len(closes),
                "start_price": prices[0]['close'],
                "end_price": prices[-1]['close'],
                "change": prices[-1]['close'] - prices[0]['close'],
                "change_percent": ((prices[-1]['close'] - prices[0]['close']) / prices[0]['close']) * 100
            }
        }
        
        logger.info(f"Retrieved {len(prices)} historical data points for {ticker}")
        return result
        
    except Exception as e:
        logger.error(f"Error retrieving historical data for {ticker}: {e}")
        return {
            "error": str(e),
            "ticker": ticker
        }

# Tool definitions for LangChain
FINANCE_TOOLS = [
    {
        "name": "retrieve_realtime_stock_price",
        "description": "Get the current real-time stock price for a given ticker symbol. Use this when the user asks about current, latest, or right now prices.",
        "function": retrieve_realtime_stock_price
    },
    {
        "name": "retrieve_historical_stock_price",
        "description": "Get historical stock prices for a given ticker symbol over a time period. Use this when the user asks about past prices, trends, or specific date ranges.",
        "function": retrieve_historical_stock_price
    }
]
