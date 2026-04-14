"""Test finance tools."""
import sys
from agent.tools.finance import retrieve_realtime_stock_price, retrieve_historical_stock_price
import json

def test_realtime_price():
    """Test real-time price retrieval."""
    print("\n" + "="*50)
    print("Testing Real-Time Stock Price")
    print("="*50)
    
    ticker = "AMZN"
    print(f"\nFetching real-time price for {ticker}...")
    
    result = retrieve_realtime_stock_price(ticker)
    
    if "error" in result:
        print(f"✗ Error: {result['error']}")
        return False
    
    print(f"\n✓ Success!")
    print(f"  Ticker: {result['ticker']}")
    print(f"  Current Price: ${result['current_price']:.2f}")
    print(f"  Previous Close: ${result['previous_close']:.2f}")
    print(f"  Change: ${result['change']:.2f} ({result['change_percent']:.2f}%)")
    print(f"  Day High: ${result['day_high']:.2f}")
    print(f"  Day Low: ${result['day_low']:.2f}")
    print(f"  Volume: {result['volume']:,}")
    
    return True

def test_historical_price():
    """Test historical price retrieval."""
    print("\n" + "="*50)
    print("Testing Historical Stock Price")
    print("="*50)
    
    ticker = "AMZN"
    period = "1mo"
    print(f"\nFetching historical prices for {ticker} (period: {period})...")
    
    result = retrieve_historical_stock_price(ticker, period=period)
    
    if "error" in result:
        print(f"✗ Error: {result['error']}")
        return False
    
    print(f"\n✓ Success!")
    print(f"  Ticker: {result['ticker']}")
    print(f"  Period: {result['period']}")
    print(f"  Data Points: {result['data_points']}")
    print(f"\n  Statistics:")
    stats = result['statistics']
    print(f"    Start Price: ${stats['start_price']:.2f}")
    print(f"    End Price: ${stats['end_price']:.2f}")
    print(f"    Min: ${stats['min']:.2f}")
    print(f"    Max: ${stats['max']:.2f}")
    print(f"    Avg: ${stats['avg']:.2f}")
    print(f"    Change: ${stats['change']:.2f} ({stats['change_percent']:.2f}%)")
    
    print(f"\n  First 3 data points:")
    for price in result['prices'][:3]:
        print(f"    {price['date']}: ${price['close']:.2f}")
    
    return True

def test_q4_2024():
    """Test Q4 2024 historical data."""
    print("\n" + "="*50)
    print("Testing Q4 2024 Historical Data")
    print("="*50)
    
    ticker = "AMZN"
    start_date = "2024-10-01"
    end_date = "2024-12-31"
    print(f"\nFetching Q4 2024 prices for {ticker}...")
    
    result = retrieve_historical_stock_price(ticker, start_date=start_date, end_date=end_date)
    
    if "error" in result:
        print(f"✗ Error: {result['error']}")
        return False
    
    print(f"\n✓ Success!")
    print(f"  Ticker: {result['ticker']}")
    print(f"  Period: {result['period']}")
    print(f"  Data Points: {result['data_points']}")
    
    stats = result['statistics']
    print(f"\n  Q4 2024 Performance:")
    print(f"    Start (Oct 1): ${stats['start_price']:.2f}")
    print(f"    End (Dec 31): ${stats['end_price']:.2f}")
    print(f"    Change: ${stats['change']:.2f} ({stats['change_percent']:.2f}%)")
    print(f"    High: ${stats['max']:.2f}")
    print(f"    Low: ${stats['min']:.2f}")
    
    return True

if __name__ == "__main__":
    print("="*50)
    print("Finance Tools Test Suite")
    print("="*50)
    
    success = True
    
    try:
        success = test_realtime_price() and success
        success = test_historical_price() and success
        success = test_q4_2024() and success
        
        if success:
            print("\n" + "="*50)
            print("✓ ALL FINANCE TOOLS TESTS PASSED!")
            print("="*50)
        else:
            print("\n" + "="*50)
            print("✗ SOME TESTS FAILED")
            print("="*50)
            sys.exit(1)
            
    except Exception as e:
        print(f"\n✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
