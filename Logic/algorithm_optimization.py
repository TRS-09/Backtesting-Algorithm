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

# Search SMA fast/slow pairs using the current indicator and portfolio APIs.
def optimise_SMA(
    risk_percentage,
    starting_cash,
    opens,
    slippage,
    fees,
    closes,
    dates,
    minimum_days,
    lows,
    highs,
):
  # Keep a valid fallback pair in case candidate signals have no usable data.
  best_fast = 10
  best_slow = 30
  highest = float("-inf")

  fast_candidates = [5, 10, 15, 20, 25, 30]
  slow_candidates = [20, 30, 40, 50, 60, 70, 80, 90, 100]

  print(
      "[DEBUG][SMA-optimization] Starting fast/slow search:"
      f" closes={len(closes)}, opens={len(opens)},"
      f" minimum_days={minimum_days}, risk_fraction={risk_percentage},"
      f" fees_enabled={fees}"
  )

  for fast in fast_candidates:
    for slow in slow_candidates:
      # Fast MA should stay shorter than slow MA for a standard crossover setup.
      if fast >= slow:
        continue

      calculator = IndicatorCalculator(
          closes=closes,
          dates=dates,
          lows=lows,
          highs=highs,
          sma_fast=int(fast),
          sma_slow=int(slow),
          sma_min_days=int(minimum_days),
      )
      candidate_signals = calculator.moving_average()

      # Match BacktestRun.run_portfolio's SMA price offset of 1.
      candidate_portfolio = Portfolio(
          opens,
          risk_percentage,
          starting_cash,
          slippage,
          fees,
          candidate_signals,
          1,
      )
      candidate_profit = candidate_portfolio.profit

      if candidate_profit > highest:
        highest = candidate_profit
        best_fast = fast
        best_slow = slow

  print(
      "[DEBUG][SMA-optimization] Search complete:"
      f" selected_fast={best_fast}, selected_slow={best_slow},"
      f" best_profit={highest}"
  )
  return best_fast, best_slow

# Search ATR multiplier values using the current indicator and portfolio APIs.
def optimise_ATR(
    risk_percentage,
    starting_cash,
    opens,
    slippage,
    fees,
    period,
    cooldown,
    closes,
    dates,
    lows,
    highs,
):
  # Keep a valid fallback multiplier in case candidate signals have no usable data.
  best_multiplier = 1.5
  highest = float("-inf")

  multiplier_candidates = [1.0, 1.25, 1.5, 2.0, 2.5, 3.0]

  print(
      "[DEBUG][ATR-optimization] Starting multiplier search:"
      f" closes={len(closes)}, opens={len(opens)}, period={period},"
      f" cooldown={cooldown}, risk_fraction={risk_percentage},"
      f" fees_enabled={fees}"
  )

  for multiplier in multiplier_candidates:
    calculator = IndicatorCalculator(
        closes=closes,
        dates=dates,
        lows=lows,
        highs=highs,
        atr_period=int(period),
        atr_multiplier=float(multiplier),
        atr_cooldown=int(cooldown),
    )
    candidate_signals = calculator.ATR_signals()

    # Match BacktestRun.run_portfolio's ATR price offset of int(period).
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
      best_multiplier = float(multiplier)
      print(
          "[DEBUG][ATR-optimization] New best multiplier:"
          f" multiplier={best_multiplier}, profit={highest}"
      )

  print(
      "[DEBUG][ATR-optimization] Search complete:"
      f" selected_multiplier={best_multiplier}, best_profit={highest}"
  )
  return best_multiplier