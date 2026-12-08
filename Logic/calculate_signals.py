from datetime import datetime


class IndicatorCalculator:
    def __init__(
        self,closes,dates,lows,highs,rsi_overbought=70,rsi_oversold=30,rsi_period=14,sma_fast=10,sma_slow=30,
        sma_min_days=14,atr_period=14,atr_multiplier=1.5,atr_cooldown=2
    ):
        # Store CSV price data and the thresholds/lookbacks used by each strategy.
        self.closes = closes
        self.dates = dates
        self.highs = highs
        self.lows = lows

        # RSI Settings
        self.rsi_overbought = rsi_overbought
        self.rsi_oversold = rsi_oversold
        self.rsi_period = rsi_period
        self.previous_rsi_overbought = 0
        self.previous_rsi_oversold = 0

        # SMA Settings
        self.sma_fast = sma_fast
        self.sma_slow = sma_slow
        self.sma_min_days = sma_min_days
        self.previous_sma_slow = 0
        self.previous_sma_fast = 0

        # ATR Settings
        self.atr_period = atr_period
        self.atr_multiplier = atr_multiplier
        self.atr_cooldown = atr_cooldown
        self.previous_atr_multiplier = 0
        print(f"[DEBUG][indicators] Calculator initialized: closes={len(self.closes)}, dates={len(self.dates)}, highs={len(self.highs)}, lows={len(self.lows)}, RSI(period={self.rsi_period}, overbought={self.rsi_overbought}, oversold={self.rsi_oversold}), SMA(fast={self.sma_fast}, slow={self.sma_slow}, cooldown={self.sma_min_days}), ATR(period={self.atr_period}, multiplier={self.atr_multiplier}, cooldown={self.atr_cooldown})")


    def moving_average(self):
        # Return one BUY/SELL/HOLD signal per close, using fast and slow close averages.
        closes = self.closes

        # Track the last trade direction and the remaining cooldown days.
        prev_signal = "HOLD"
        MA_signals = []
        days_to_wait = 0
        print(f"[DEBUG][indicators][SMA] Generating signals: close_count={len(closes)}, fast_period={self.sma_fast}, slow_period={self.sma_slow}, cooldown_days={self.sma_min_days}")

        # pad first sma_slow days with HOLD so signals align with closes
        for _ in range(self.sma_slow):
            MA_signals.append("HOLD")

        for i in range(self.sma_slow, len(closes)):
            # Both averages use closes before index i; their crossover determines the signal.
            slow_avg = sum(closes[i - self.sma_slow : i]) / self.sma_slow
            fast_avg = sum(closes[i - self.sma_fast : i]) / self.sma_fast

            # BUY signal
            if fast_avg > slow_avg and days_to_wait == 0 and prev_signal != "BUY":
                MA_signals.append("BUY")
                prev_signal = "BUY"
                days_to_wait = self.sma_min_days
                print(f"[DEBUG][indicators][SMA] BUY at close_index={i}: fast_average={fast_avg:.6f}, slow_average={slow_avg:.6f}, cooldown={days_to_wait}")

            # SELL signal
            elif fast_avg < slow_avg and days_to_wait == 0 and prev_signal != "SELL":
                MA_signals.append("SELL")
                prev_signal = "SELL"
                days_to_wait = self.sma_min_days
                print(f"[DEBUG][indicators][SMA] SELL at close_index={i}: fast_average={fast_avg:.6f}, slow_average={slow_avg:.6f}, cooldown={days_to_wait}")

            # HOLD
            else:
                MA_signals.append("HOLD")

                # cooldown countdown
                if days_to_wait > 0:
                    days_to_wait -= 1

        print(f"[DEBUG][indicators][SMA] Signal generation complete: total={len(MA_signals)}, BUY={MA_signals.count('BUY')}, SELL={MA_signals.count('SELL')}, HOLD={MA_signals.count('HOLD')}")
        return MA_signals

    def calculate_RSI(self):
        # Build RSI values from close-to-close gains and losses; the first period seeds averages.
        closes = self.closes
        period = self.rsi_period

        RSI_list = []
        if len(closes) < period + 1:
            print(f"[DEBUG][indicators][RSI] Insufficient close history: closes={len(closes)}, required_at_least={period + 1}; returning no RSI values")
            return []
        print(f"[DEBUG][indicators][RSI] Calculating smoothed RSI: close_count={len(closes)}, period={period}")

        # Average gains/losses are smoothed as each new close is processed.
        total_gains = 0.0
        total_losses = 0.0

        for i in range(1, period + 1):
            change = closes[i] - closes[i - 1]
            total_gains += max(change, 0.0)
            total_losses += max(-change, 0.0)

        avg_gain = total_gains / period
        avg_loss = total_losses / period

        for i in range(period + 1, len(closes)):
            change = closes[i] - closes[i - 1]
            gain = max(change, 0)
            loss = max(-change, 0)

            avg_gain = (avg_gain * (period - 1) + gain) / period
            avg_loss = (avg_loss * (period - 1) + loss) / period

            if avg_loss == 0:
                RSI = 100.0
            else:
                RS = avg_gain / avg_loss
                RSI = 100 - (100 / (1 + RS))

            RSI_list.append(RSI)

        print(f"[DEBUG][indicators][RSI] Calculation complete: values={len(RSI_list)}, first_value={RSI_list[0] if RSI_list else None}, last_value={RSI_list[-1] if RSI_list else None}")
        return RSI_list

    def RSI_signals(self):
        # Convert RSI threshold crossings into trade signals, respecting the configured cooldown.
        RSI_list = self.calculate_RSI()
        minimum_days = self.sma_min_days
        overbuy = self.rsi_overbought
        oversell = self.rsi_oversold

        prev_signal = "HOLD"
        signals = []
        if not RSI_list:
            print("[DEBUG][indicators][RSI] No RSI values available; returning an empty signal list")
            return signals
        print(f"[DEBUG][indicators][RSI] Generating threshold-crossing signals: values={len(RSI_list)}, oversold={oversell}, overbought={overbuy}, cooldown_days={minimum_days}")

        # prev lets the loop detect crossing back through an oversold/overbought threshold.
        prev = RSI_list[0]
        days_to_wait = 0

        for rsi in RSI_list:
            if prev < oversell and rsi >= oversell and days_to_wait == 0 and prev_signal != "BUY":
                signals.append("BUY")
                prev_signal = "BUY"
                if minimum_days != 0:
                    days_to_wait = minimum_days + 1
                print(f"[DEBUG][indicators][RSI] BUY at RSI_index={len(signals) - 1}: crossed up through oversold threshold {oversell} ({prev:.4f} -> {rsi:.4f}), cooldown={days_to_wait}")

            elif prev > overbuy and rsi <= overbuy and days_to_wait == 0 and prev_signal != "SELL":
                signals.append("SELL")
                prev_signal = "SELL"
                if minimum_days != 0:
                    days_to_wait = minimum_days + 1
                print(f"[DEBUG][indicators][RSI] SELL at RSI_index={len(signals) - 1}: crossed down through overbought threshold {overbuy} ({prev:.4f} -> {rsi:.4f}), cooldown={days_to_wait}")

            else:
                signals.append("HOLD")
                prev_signal = "HOLD"
                if days_to_wait > 0:
                    days_to_wait -= 1

            prev = rsi

        print(f"[DEBUG][indicators][RSI] Signal generation complete: total={len(signals)}, BUY={signals.count('BUY')}, SELL={signals.count('SELL')}, HOLD={signals.count('HOLD')}")
        return signals

    def calculate_ATR(self):
        """function to calculate raw ATR values."""
        # Use each day's high/low and the prior close to capture gaps in True Range.
        highs = self.highs
        lows = self.lows
        closes = self.closes
        period = self.atr_period

        if len(highs) < period + 1:
            print(f"[DEBUG][indicators][ATR] Insufficient high/low history: highs={len(highs)}, required_at_least={period + 1}; returning no ATR values")
            return []
        print(f"[DEBUG][indicators][ATR] Calculating true range and Wilder-smoothed ATR: highs={len(highs)}, lows={len(lows)}, closes={len(closes)}, period={period}")

        TR_list = []

        #Compute True Range for each day
        for i in range(1, len(highs)):
            high = highs[i]
            low = lows[i]
            prev_close = closes[i - 1]

            tr = max(
                high - low,
                abs(high - prev_close),
                abs(low - prev_close)
            )
            TR_list.append(tr)

        # Seed ATR with first period TR average
        first_atr = sum(TR_list[:period]) / period
        ATR_values = [first_atr]

        #Wilder smoothing for remaining ATR values
        prev_atr = first_atr
        for tr in TR_list[period:]:
            atr = ((prev_atr * (period - 1)) + tr) / period
            ATR_values.append(atr)
            prev_atr = atr

        print(f"[DEBUG][indicators][ATR] Calculation complete: values={len(ATR_values)}, first_value={ATR_values[0] if ATR_values else None}, last_value={ATR_values[-1] if ATR_values else None}")
        return ATR_values

    def ATR_signals(self):
        """Generates BUY/SELL/HOLD signals using an ATR Volatility Breakout model."""
        # Compare each close with bands around the previous close, scaled by ATR.
        atr_values = self.calculate_ATR()
        closes = self.closes
        period = self.atr_period
        cooldown = self.atr_cooldown
        multiplier = self.atr_multiplier

        signals = []
        if not atr_values:
            print("[DEBUG][indicators][ATR] No ATR values available; returning an empty signal list")
            return signals

        # Pad initial days where ATR isn't available to keep output aligned with closes length
        padding_count = len(closes) - len(atr_values)
        print(f"[DEBUG][indicators][ATR] Generating breakout signals: ATR_values={len(atr_values)}, initial_hold_padding={padding_count}, period={period}, multiplier={multiplier}, cooldown_days={cooldown}")
        for _ in range(padding_count):
            signals.append("HOLD")

        prev_signal = "HOLD"
        days_to_wait = 0

        for k, atr in enumerate(atr_values):
            # ATR starts after its lookback, so k is shifted to the matching close index.
            i = period + k
            curr_close = closes[i]
            prev_close = closes[i - 1]

            # Breakout logic using dynamic multiplier
            upper_band = prev_close + (atr * multiplier)
            lower_band = prev_close - (atr * multiplier)

            # BUY signal (bullish volatility breakout)
            if curr_close > upper_band and days_to_wait == 0 and prev_signal != "BUY":
                signals.append("BUY")
                prev_signal = "BUY"
                days_to_wait = cooldown
                print(f"[DEBUG][indicators][ATR] BUY at close_index={i}: close={curr_close}, previous_close={prev_close}, ATR={atr}, upper_band={upper_band}, cooldown={days_to_wait}")

            # SELL signal (bearish volatility breakdown)
            elif curr_close < lower_band and days_to_wait == 0 and prev_signal != "SELL":
                signals.append("SELL")
                prev_signal = "SELL"
                days_to_wait = cooldown
                print(f"[DEBUG][indicators][ATR] SELL at close_index={i}: close={curr_close}, previous_close={prev_close}, ATR={atr}, lower_band={lower_band}, cooldown={days_to_wait}")

            # HOLD
            else:
                signals.append("HOLD")
                if days_to_wait > 0:
                    days_to_wait -= 1

        print(f"[DEBUG][indicators][ATR] Signal generation complete: total={len(signals)}, BUY={signals.count('BUY')}, SELL={signals.count('SELL')}, HOLD={signals.count('HOLD')}")
        return signals
