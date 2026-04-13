"""LangChain tool wrappers for finance functions."""
from langchain_core.tools import tool
from typing import Optional
from .finance import retrieve_realtime_stock_price, retrieve_historical_stock_price
from .rag_tools import search_financial_documents
import json

@tool
def get_realtime_stock_price(ticker: str) -> str:
    """
    Get the current real-time stock price for a given ticker symbol.
    
    Use this tool when the user asks about:
    - Current price
    - Latest price
    - Right now price
    - Today's price
    
    Args:
        ticker: Stock ticker symbol (e.g., 'AMZN', 'AAPL', 'GOOGL')
        
    Returns:
        JSON string with current price and related information
        
    Example:
        get_realtime_stock_price("AMZN")
    """
    result = retrieve_realtime_stock_price(ticker)
    return json.dumps(result, indent=2)

@tool
def get_historical_stock_price(
    ticker: str,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: str = "1mo"
) -> str:
    """
    Get historical stock prices for a given ticker symbol over a time period.
    
    Use this tool when the user asks about:
    - Past prices
    - Historical data
    - Price trends
    - Specific date ranges
    - Q4 last year, last month, etc.
    
    Args:
        ticker: Stock ticker symbol (e.g., 'AMZN', 'AAPL', 'GOOGL')
        start_date: Start date in YYYY-MM-DD format (optional)
        end_date: End date in YYYY-MM-DD format (optional)
        period: Period if dates not specified. Options: 1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, 10y, ytd, max
        
    Returns:
        JSON string with historical price data and statistics
        
    Examples:
        get_historical_stock_price("AMZN", period="1mo")
        get_historical_stock_price("AMZN", start_date="2024-10-01", end_date="2024-12-31")
    """
    result = retrieve_historical_stock_price(
        ticker=ticker,
        start_date=start_date,
        end_date=end_date,
        period=period
    )
    return json.dumps(result, indent=2)

# List of all tools
LANGCHAIN_TOOLS = [
    get_realtime_stock_price,
    get_historical_stock_price,
    search_financial_documents,
]
