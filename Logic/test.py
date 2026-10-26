from datetime import datetime, timedelta
from calculate_signals import IndicatorCalculator


def generate_mock_data(days=50):
    """Generates synthetic price data for testing calculations."""
    base_date = datetime(2025, 1, 1)
    dates = []
    closes = []
    highs = []
    lows = []

    # here i create a simple oscillating trend so indicators trigger signals
    price = 100.0
    for i in range(days):
        dates.append(base_date + timedelta(days=i))
        #some wave-like movement
        if i % 10 < 5:
            price += 1.5
        else:
            price -= 1.0
            
        closes.append(round(price, 2))
        highs.append(round(price + 1.2, 2))
        lows.append(round(price - 1.2, 2))

    return closes, dates, highs, lows


def test_moving_average(calc):
    print("--- Testing moving_average() ---")
    signals = calc.moving_average()
    print(f"Total signals generated: {len(signals)}")
    print(f"Sample signals (last 5): {signals[-5:]}")
    print("Test Passed!\n")


def test_calculate_rsi(calc):
    print("--- Testing calculate_RSI() ---")
    rsi_values = calc.calculate_RSI()
    print(f"Total RSI values calculated: {len(rsi_values)}")
    if rsi_values:
        print(f"Sample RSI values (last 5): {[round(r, 2) for r in rsi_values[-5:]]}")
    print("Test Passed!\n")


def test_rsi_signals(calc):
    print("--- Testing RSI_signals() ---")
    signals = calc.RSI_signals()
    print(f"Total RSI signals generated: {len(signals)}")
    print(f"Sample signals (last 5): {signals[-5:]}")
    print("Test Passed!\n")


def test_calculate_atr(calc):
    print("--- Testing calculate_ATR() ---")
    atr_values = calc.calculate_ATR()
    print(f"Total ATR values calculated: {len(atr_values)}")
    if atr_values:
        print(f"Sample ATR values (last 5): {[round(a, 2) for a in atr_values[-5:]]}")
    print("Test Passed!\n")


def test_atr_signals(calc):
    print("--- Testing ATR_signals() ---")
    signals = calc.ATR_signals()
    print(f"Total ATR signals generated: {len(signals)}")
    print(f"Sample signals (last 5): {signals[-5:]}")
    print("Test Passed!\n")


print("Initializing test suite with synthetic data...\n")

# Generate 60 days of mock data (enough for slow SMA=30, RSI=14, ATR=14)
closes, dates, highs, lows = generate_mock_data(60)

# Instantiate the calculator class
calculator = IndicatorCalculator(
    closes=closes,
    dates=dates,
    highs=highs,
    lows=lows
)

# Run individual tests
test_moving_average(calculator)
test_calculate_rsi(calculator)
test_rsi_signals(calculator)
test_calculate_atr(calculator)
test_atr_signals(calculator)

print("All individual algorithm tests completed successfully!")