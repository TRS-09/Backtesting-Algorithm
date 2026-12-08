from Logic.portfolio import Portfolio
from Logic.calculate_signals import IndicatorCalculator

# Search RSI threshold pairs using the current indicator and portfolio APIs.
def optimise_RSI(risk_percentage,starting_cash,opens,slippage,fees,period,closes,dates,minimum_days,lows,highs):
    # Keep a valid fallback pair in case the candidate signals contain no usable data.
    best_overbuy = 70
    best_oversell = 30
    highest = float("-inf")

    # Evaluate all 81 combinations in the existing coarse threshold grid.
    print(f"[DEBUG][RSI-optimization] Starting 9x9 threshold search: closes={len(closes)}, opens={len(opens)}, period={period}, cooldown_days={minimum_days}, risk_fraction={risk_percentage}, fees_enabled={fees}")
    for i in range(1, 10):
        oversell = i * 5
        for j in range(1, 10):
            overbuy = 100 - j * 5

            # Pass the OHLC series and RSI settings by name to match the current
            # IndicatorCalculator signature and avoid positional argument shifts.
            calculator = IndicatorCalculator(
                closes=closes,
                dates=dates,
                lows=lows,
                highs=highs,
                rsi_overbought=overbuy,
                rsi_oversold=oversell,
                rsi_period=int(period),
                sma_min_days=int(minimum_days),
            )
            candidate_signals = calculator.RSI_signals()

            # Use the same RSI price offset as BacktestRun.run_portfolio so the
            # optimization score matches the portfolio that will be displayed.
            candidate_portfolio = Portfolio(
                opens,
                risk_percentage,
                starting_cash,
                slippage,
                fees,
                candidate_signals,
                int(period),
            )
            candidate_profit = candidate_portfolio.profit

            if candidate_profit > highest:
                highest = candidate_profit
                best_overbuy = overbuy
                best_oversell = oversell
                print(f"[DEBUG][RSI-optimization] New best pair: overbought={best_overbuy}, oversold={best_oversell}, profit={highest}")

    print(f"[DEBUG][RSI-optimization] Search complete: selected_overbought={best_overbuy}, selected_oversold={best_oversell}, best_profit={highest}")
    return best_overbuy, best_oversell


