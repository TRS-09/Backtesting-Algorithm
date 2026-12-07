from portfolio import Portfolio
from calculate_signals import IndicatorCalculator

# Choose RSI thresholds manually, reuse the previous pair, or brute-force a new pair.
def best_RSI_range(risk_percentage,starting_cash,opens,slippage,fees,prev_overbuy,prev_oversell,ind,period,closes,dates,minimum_days,lows,highs):
    # Use the selected method to set thresholds on ind, then return the chosen pair.
    print(f"[DEBUG][RSI-range] Choosing thresholds: closes={len(closes)}, dates={len(dates)}, period={period}, risk_fraction={risk_percentage}, starting_cash={starting_cash}, previous_pair=({prev_overbuy}, {prev_oversell})")
    choose_RSI_range = ""
    while choose_RSI_range not in ["1","2","3"]:
        choose_RSI_range = input("Do you wish to use your own RSI range, previous, or find a new one? (1,2,3) ")
        
    if choose_RSI_range == "2":
        if prev_overbuy is not None and prev_oversell is not None:
            best_overbuy = prev_overbuy
            best_oversell = prev_oversell
            print(f"[DEBUG][RSI-range] Reusing previous thresholds: overbought={best_overbuy}, oversold={best_oversell}")
        else:
            while choose_RSI_range == "2":
                print("[DEBUG][RSI-range] Previous thresholds were requested but no saved pair exists; prompting for another selection")
                choose_RSI_range = input("Do you wish to use your own RSI range, previous, or find a new one? (1,2,3) ")

    if choose_RSI_range == "1":
        best_overbuy = int(input("Enter overbuy point: "))
        best_oversell = int(input("Enter oversell point: "))
        print(f"[DEBUG][RSI-range] Manual thresholds entered: overbought={best_overbuy}, oversold={best_oversell}")


    if choose_RSI_range == "3":
        # Test threshold pairs on a coarse grid and retain the highest portfolio profit.
        highest = 0
        # Search a coarse grid of RSI thresholds and keep the most profitable pair.
        print("[DEBUG][RSI-range] Starting brute-force search across the configured 9 by 9 threshold grid")
        for i in range(1, 10):
            oversell = i * 5
            for j in range(1, 10):
                overbuy = 100 - j * 5
                testRSIsignals = IndicatorCalculator(closes, dates, minimum_days, period, overbuy, oversell,lows,highs).RSI_signals()
                testRSIprofit = Portfolio(opens, risk_percentage, starting_cash, slippage, fees,testRSIsignals,period + 3).profit
                print(f"[DEBUG][RSI-range] Candidate result: overbought={overbuy}, oversold={oversell}, profit={testRSIprofit}, current_best={highest}")
                while testRSIprofit > highest:
                    highest = testRSIprofit
                    best_overbuy = overbuy
                    best_oversell = oversell
                    print(f"[DEBUG][RSI-range] New best threshold pair: overbought={best_overbuy}, oversold={best_oversell}, profit={highest}")


    ind.overbuy = best_overbuy
    ind.oversell = best_oversell
    print(f"[DEBUG][RSI-range] Selected thresholds stored on indicator: overbought={best_overbuy}, oversold={best_oversell}")
    return best_overbuy, best_oversell
