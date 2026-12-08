from datetime import datetime, timedelta
from PySide6.QtCore import QObject, Signal

from Logic.csv_processing import ProcessCSV
from Logic.calculate_signals import IndicatorCalculator
from Logic.portfolio import Portfolio

# algorithm optimisation
from Logic.algorithm_optimization import optimise_RSI, optimise_SMA, optimise_ATR


# ============================================================
# PLOTTING DATA PREP
# ============================================================

# Fills in non-trading days (like weekends) so line plots don't jump awkwardly across gaps
class PlotData:
    def __init__(self, dates, delay, portfolio_values, format):
        # Store trading data, then derive calendar-aligned x/y values and year tick positions.
        self.dates = list(dates) if dates else []
        self.format = format
        self.portfolio_values = list(portfolio_values) if portfolio_values else []
        self.delay = max(0, int(delay))

        self.calendar_dates = self.plotting_dates(self.dates)
        self.portfolio_plot = self.graph_plot_values(
            self.dates, self.portfolio_values, self.delay
        )
        self.year_tick_indices = self.build_year_tick_indices(self.calendar_dates)
        print(f"[DEBUG][plot-data] Prepared calendar-aligned series: trading_dates={len(self.dates)}, portfolio_values={len(self.portfolio_values)}, delay={self.delay}, calendar_dates={len(self.calendar_dates)}, plotted_values={len(self.portfolio_plot)}, year_ticks={len(self.year_tick_indices)}, date_format={self.format!r}")

    def plotting_dates(self, dates):
        # Expand the CSV trading dates with calendar dates for weekends and other market closures.
        # Expects trading dates in YYYY-MM-DD format, ascending
        if not dates:
            print("[DEBUG][plot-data] No trading dates supplied; calendar date expansion returned an empty list")
            return []

        dates_plt = []

        for i in range(0, len(dates) - 1):
            prev_date = datetime.strptime(dates[i], self.format)
            present_date = datetime.strptime(dates[i + 1], self.format)
            gap = (present_date - prev_date).days - 1

            # Add the current trading day first
            dates_plt.append(str(prev_date.date()))

            # Fill any missing calendar days (weekends, bank holidays, etc.)
            if gap > 0:
                for _ in range(gap):
                    prev_date = prev_date + timedelta(days=1)
                    dates_plt.append(str(prev_date.date()))

        # Loop stops one short of the end, so append the final date manually
        dates_plt.append(dates[-1])
        print(f"[DEBUG][plot-data] Expanded {len(dates)} trading dates to {len(dates_plt)} calendar dates; first={dates_plt[0] if dates_plt else None!r}, last={dates_plt[-1] if dates_plt else None!r}")
        return dates_plt

    def graph_plot_values(self, dates, portfolio_values, delay):
        # Align the portfolio values with calendar_dates, carrying balances over closed days.
        # Line up the start of the plotted series with where the strategy actually starts
        if not self.calendar_dates or not dates or not portfolio_values:
            print(f"[DEBUG][plot-data] Cannot align portfolio values: calendar_dates={len(self.calendar_dates)}, trading_dates={len(dates)}, portfolio_values={len(portfolio_values)}")
            return []

        offset = self.find_offset(self.calendar_dates, dates, delay)
        new_portfolio_values = [None] * offset
        print(f"[DEBUG][plot-data] Aligning portfolio values: calendar_days={len(self.calendar_dates)}, trading_days={len(dates)}, portfolio_points={len(portfolio_values)}, delay={delay}, calendar_offset={offset}")

        # Map dates to a set for O(1) lookup while scanning calendar days
        trading_day_set = set(dates)
        j = 0
        last_val = portfolio_values[0]

        for cal_day in self.calendar_dates[offset:]:
            if j < len(portfolio_values):
                last_val = portfolio_values[j]

            if cal_day in trading_day_set and j < len(portfolio_values):
                new_portfolio_values.append(portfolio_values[j])
                j += 1
            else:
                # Hold the last known portfolio value on days the market is closed
                new_portfolio_values.append(last_val)

        print(f"[DEBUG][plot-data] Portfolio alignment complete: plotted_points={len(new_portfolio_values)}, leading_empty_points={offset}, values_consumed={j}")
        return new_portfolio_values

    def find_offset(self, plting_dates, dates, delay):
        # Return the calendar index of the first trading date represented by the portfolio.
        # Find where the trading day at `delay` lands in the full calendar date list
        if not dates or not plting_dates:
            print(f"[DEBUG][plot-data] Offset defaulted to zero because a date list is empty: calendar_dates={len(plting_dates)}, trading_dates={len(dates)}, delay={delay}")
            return 0

        safe_delay = min(delay, len(dates) - 1)
        trade_date = dates[safe_delay]

        for idx, cal_day in enumerate(plting_dates):
            if cal_day == trade_date:
                print(f"[DEBUG][plot-data] Matched delay date {trade_date!r} at calendar index {idx}")
                return idx

        print(f"[DEBUG][plot-data] Delay date {trade_date!r} was not found in calendar dates; using offset 0")
        return 0

    def build_year_tick_indices(self, calendar_dates):
        # Return calendar-list positions where the displayed year changes.
        # Grab the index each time the year changes so x-axis ticks stay readable
        if not calendar_dates:
            print("[DEBUG][plot-data] No calendar dates supplied; year tick list is empty")
            return []

        tick_indices = []
        last_year = None

        for idx, dt_str in enumerate(calendar_dates):
            year = dt_str.split("-")[0]
            if year != last_year:
                tick_indices.append(idx)
                last_year = year

        # Include the last date if there is a wide enough gap after the final year tick
        if tick_indices and (len(calendar_dates) - 1 - tick_indices[-1] > 100):
            tick_indices.append(len(calendar_dates) - 1)

        print(f"[DEBUG][plot-data] Year tick indices built: count={len(tick_indices)}, indices={tick_indices}")
        return tick_indices

    def build_savings_series(self, starting_cash, start_year, end_year, calendar_dates, rate=0.05):
        # Build benchmark points at year ticks; x_values are calendar indices and y_values are balances.
        x_values = [0]
        y_values = [starting_cash]
        print(f"[DEBUG][plot-data][savings] Building benchmark: starting_cash={starting_cash}, years={start_year}-{end_year}, annual_rate={rate}, calendar_dates={len(calendar_dates)}, year_ticks={self.year_tick_indices}")

        for i in range(len(self.year_tick_indices)-1):
            initial_tick = datetime.strptime(calendar_dates[self.year_tick_indices[i]], self.format).date()
            next_tick = datetime.strptime(calendar_dates[self.year_tick_indices[i+1]], self.format).date()

            print(f"[DEBUG][plot-data][savings] Compounding interval {i}: from={calendar_dates[self.year_tick_indices[i]]} to={calendar_dates[self.year_tick_indices[i+1]]}")

            # Compound by the actual elapsed days between consecutive calendar ticks.
            gap = (next_tick-initial_tick).days
            print(f"[DEBUG][plot-data][savings] Elapsed calendar days in interval={gap}")

            x_values.append(self.year_tick_indices[i+1])
            y_values.append(y_values[i] * ((rate+1)**(gap/365)))

        print(f"[DEBUG][plot-data][savings] Benchmark points ready: x_indices={x_values}, balances={y_values}")

        return {
            "x": x_values,
            "y": y_values,
            "label": f"Savings Account ({int(rate * 100)}% AER)",
        }


# ============================================================
# BACKTEST STATE & EXECUTION
# ============================================================

class RecieveData(QObject):

    # Tells the GUI we have everything needed to kick off a backtest
    ready_to_backtest = Signal()

    def __init__(self):
        super().__init__()

        # Track whether each required input group has come in from the UI
        self.settings_present = False
        self.years_present = False
        self.file_present = False
        self.base_settings_present = False

        # Date range and CSV info
        self.start_year = None
        self.end_year = None
        self.csvdata = None
        self.file = ""

        # Price/date series
        self.columns_present = []
        self.dates = []
        self.opens = []
        self.closes = []
        self.highs = []
        self.lows = []

        # Raw settings payloads
        self.settings = {}
        self.base_settings = []

        # Default strategy parameters (overwritten once settings arrive)
        self.rsi_overbought = 70
        self.rsi_oversold = 30
        self.rsi_period = 14
        self.sma_fast = 10
        self.sma_slow = 30
        self.sma_min_days = 14
        self.atr_period = 14
        self.atr_multiplier = 1.5
        self.atr_cooldown = 2

        # Stored trained (optimised) values for reuse across runs
        self.trained_rsi_overbought = None
        self.trained_rsi_oversold = None
        self.trained_sma_fast = None
        self.trained_sma_slow = None
        self.trained_atr_multiplier = None

    def ready(self):
        # Only ready once file, years, indicator settings, and base settings are all in
        print(f"[DEBUG][input-state] Readiness check: settings={self.settings_present}, years={self.years_present}, file={self.file_present}, base_settings={self.base_settings_present}")
        return all([
            self.settings_present,
            self.years_present,
            self.file_present,
            self.base_settings_present,
        ])

    def recieve_years(self, years: list):
        # Store the [start_year, end_year] pair sent by the upload screen.
        self.start_year = years[0]
        self.end_year = years[1]
        print(f"[DEBUG][input-state] Year window received from upload screen: start_year={self.start_year}, end_year={self.end_year}")
        self.years_present = True
        if self.ready():
            print("[DEBUG][input-state] All required input groups are now present after receiving years; emitting ready_to_backtest")
            self.ready_to_backtest.emit()

    def receive_file(self, input_file: str):
        # Store the selected CSV path from the upload screen.
        self.file = input_file
        self.file_present = True
        print(f"[DEBUG][input-state] CSV path received from upload screen: path={self.file!r}")
        if self.ready():
            print("[DEBUG][input-state] All required input groups are now present after receiving the CSV path; emitting ready_to_backtest")
            self.ready_to_backtest.emit()

    def recieve_settings(self, settings: dict):
        # Store GUI dropdown values and convert them to the numeric types used by indicators.
        self.settings = settings

        # Pull typed values out of the settings dict with sensible defaults
        self.rsi_overbought = int(self.settings.get("rsi_overbought", 70))
        self.rsi_oversold = int(self.settings.get("rsi_oversold", 30))
        self.rsi_period = int(self.settings.get("rsi_period", 14))

        self.sma_fast = int(self.settings.get("sma_fast", 10))
        self.sma_slow = int(self.settings.get("sma_slow", 30))
        self.sma_min_days = int(self.settings.get("sma_min_days", 14))

        self.atr_period = int(self.settings.get("atr_period", 14))
        self.atr_multiplier = float(self.settings.get("atr_multiplier", 1.5))
        self.atr_cooldown = int(self.settings.get("atr_cooldown", 2))

        print(f"[DEBUG][input-state] Indicator settings received and converted: raw={self.settings}, RSI(overbought={self.rsi_overbought}, oversold={self.rsi_oversold}, period={self.rsi_period}), SMA(fast={self.sma_fast}, slow={self.sma_slow}, cooldown={self.sma_min_days}), ATR(period={self.atr_period}, multiplier={self.atr_multiplier}, cooldown={self.atr_cooldown})")
        self.settings_present = True
        if self.ready():
            print("[DEBUG][input-state] All required input groups are now present after receiving indicator settings; emitting ready_to_backtest")
            self.ready_to_backtest.emit()

    def recieve_columns(self, columns_present: list):
        # Store the detected CSV columns sent after validation.
        self.columns_present = columns_present
        print(f"[DEBUG][input-state] Validated CSV column order received: {self.columns_present}")
        if self.ready():
            print("[DEBUG][input-state] All required input groups are now present after receiving CSV columns; emitting ready_to_backtest")
            self.ready_to_backtest.emit()

    def recieve_base_settings(self, base_settings: list):
        # Store the home screen's [fees_enabled, starting_cash, risk_percent] values.
        self.base_settings = base_settings
        self.base_settings_present = True
        print(f"[DEBUG][input-state] Portfolio settings received: fees_enabled={self.base_settings[0] if self.base_settings else None}, starting_cash={self.base_settings[1] if len(self.base_settings) > 1 else None}, risk_percent={self.base_settings[2] if len(self.base_settings) > 2 else None}")
        if self.ready():
            print("[DEBUG][input-state] All required input groups are now present after receiving portfolio settings; emitting ready_to_backtest")
            self.ready_to_backtest.emit()


class BacktestRun(QObject):

    results_ready = Signal(list)
    ready_to_results = Signal()
    RSI_optimised = Signal(bool)
    ATR_optimised = Signal(bool)
    SMA_optimised = Signal(bool)

    def __init__(self, logic_handler):
        super().__init__()
        # Keep the input-state object; calculate_signals fills CSV and strategy data for a run.
        self.logic = logic_handler
        self.CSV = None
        self.Signals = None
        self.optimise_SMA_bool = False
        self.optimise_ATR_bool = False
        self.optimise_RSI_bool = False

    # recieve the signals from the home screen
    def recieve_optimise_SMA(self, value: bool):
        self.optimise_SMA_bool = value
        print("sma to ", value)

    def recieve_optimise_ATR(self, value: bool):
        self.optimise_ATR_bool = value
        print("atr to ", value)

    def recieve_optimise_RSI(self, value: bool):
        self.optimise_RSI_bool = value
        print("rsi to ", value)

    def calculate_signals(self):
        # Load the selected CSV window, then calculate SMA, RSI, and ATR signal lists.
        print(f"[DEBUG][backtest] Preparing input data for CSV={self.logic.file!r}, requested_years={self.logic.start_year}-{self.logic.end_year}")
        self.CSV = ProcessCSV(self.logic.file)
        if not self.CSV.fatalerror:
            self.CSV.load_price_data(self.logic.start_year, self.logic.end_year)
            print(f"[DEBUG][backtest] CSV window loaded: dates={len(self.CSV.dates)}, opens={len(self.CSV.opens)}, closes={len(self.CSV.closes)}, highs={len(self.CSV.highs)}, lows={len(self.CSV.lows)}")
        else:
            print(f"[DEBUG][backtest] CSV validation marked the file as fatal: {self.logic.file!r}")
            raise ValueError("fatal error in the CSV")

        # Generate signals for all three strategies
        self.Signals = IndicatorCalculator(
            self.CSV.closes, self.CSV.dates, self.CSV.lows, self.CSV.highs,
            self.logic.rsi_overbought, self.logic.rsi_oversold, self.logic.rsi_period,
            self.logic.sma_fast, self.logic.sma_slow, self.logic.sma_min_days,
            self.logic.atr_period, self.logic.atr_multiplier, self.logic.atr_cooldown
        )

        # Optimise RSI and store trained values on both logic and Signals
        if self.optimise_RSI_bool:
            risk_pct = float(self.logic.base_settings[2])
            risk_decimal = risk_pct / 100.0
            starting_cash = float(self.logic.base_settings[1])
            best_overbought, best_oversold = optimise_RSI(
                risk_percentage=risk_decimal,
                starting_cash=starting_cash,
                opens=self.CSV.opens,
                slippage=0.001,
                fees=bool(self.logic.base_settings[0]),
                period=self.logic.rsi_period,
                closes=self.CSV.closes,
                dates=self.CSV.dates,
                minimum_days=self.logic.sma_min_days,
                lows=self.CSV.lows,
                highs=self.CSV.highs,
            )

            self.Signals.rsi_overbought = self.logic.trained_rsi_overbought = best_overbought
            self.Signals.rsi_oversold = self.logic.trained_rsi_oversold = best_oversold
            print(f"[DEBUG][backtest] Optimized RSI thresholds applied: overbought={best_overbought}, oversold={best_oversold}")

            self.RSI_optimised.emit(True)

        # Optimise SMA (fast and slow) and store trained values on both logic and Signals
        if self.optimise_SMA_bool:
            risk_pct = float(self.logic.base_settings[2])
            risk_decimal = risk_pct / 100.0
            starting_cash = float(self.logic.base_settings[1])
            best_fast, best_slow = optimise_SMA(
                risk_percentage=risk_decimal,
                starting_cash=starting_cash,
                opens=self.CSV.opens,
                slippage=0.001,
                fees=bool(self.logic.base_settings[0]),
                closes=self.CSV.closes,
                dates=self.CSV.dates,
                minimum_days=self.logic.sma_min_days,
                lows=self.CSV.lows,
                highs=self.CSV.highs,
            )

            self.Signals.sma_fast = self.logic.trained_sma_fast = best_fast
            self.Signals.sma_slow = self.logic.trained_sma_slow = best_slow
            print(f"[DEBUG][backtest] Optimized SMA thresholds applied: fast={best_fast}, slow={best_slow}")

            self.SMA_optimised.emit(True)

        # Optimise ATR multiplier and store trained value on both logic and Signals
        if self.optimise_ATR_bool:
            risk_pct = float(self.logic.base_settings[2])
            risk_decimal = risk_pct / 100.0
            starting_cash = float(self.logic.base_settings[1])
            best_atr_multiplier = optimise_ATR(
                risk_percentage=risk_decimal,
                starting_cash=starting_cash,
                opens=self.CSV.opens,
                slippage=0.001,
                fees=bool(self.logic.base_settings[0]),
                period=self.logic.atr_period,
                cooldown=self.logic.atr_cooldown,
                closes=self.CSV.closes,
                dates=self.CSV.dates,
                lows=self.CSV.lows,
                highs=self.CSV.highs,
            )

            self.Signals.atr_multiplier = self.logic.trained_atr_multiplier = best_atr_multiplier
            print(f"[DEBUG][backtest] Optimized ATR multiplier applied: multiplier={best_atr_multiplier}")

            self.ATR_optimised.emit(True)

        self.sma_signals = self.Signals.moving_average()
        self.rsi_signals = self.Signals.RSI_signals()
        self.atr_signals = self.Signals.ATR_signals()
        print(f"[DEBUG][backtest] Primary signal lists calculated: SMA={len(self.sma_signals)}, RSI={len(self.rsi_signals)}, ATR={len(self.atr_signals)}")

        self.all_signals = {
            "SMA": self.Signals.moving_average(),
            "RSI": self.Signals.RSI_signals(),
            "ATR": self.Signals.ATR_signals(),
        }

    def use_trained_values(self):
        # Copy any stored trained indicator parameters into active logic (and current Signals if present).
        applied = []

        if self.logic.trained_rsi_overbought is not None and self.logic.trained_rsi_oversold is not None:
            self.logic.rsi_overbought = self.logic.trained_rsi_overbought
            self.logic.rsi_oversold = self.logic.trained_rsi_oversold
            if self.Signals is not None:
                self.Signals.rsi_overbought = self.logic.trained_rsi_overbought
                self.Signals.rsi_oversold = self.logic.trained_rsi_oversold
            applied.append(f"RSI=({self.logic.rsi_oversold}, {self.logic.rsi_overbought})")

        if self.logic.trained_sma_fast is not None and self.logic.trained_sma_slow is not None:
            self.logic.sma_fast = self.logic.trained_sma_fast
            self.logic.sma_slow = self.logic.trained_sma_slow
            if self.Signals is not None:
                self.Signals.sma_fast = self.logic.trained_sma_fast
                self.Signals.sma_slow = self.logic.trained_sma_slow
            applied.append(f"SMA=({self.logic.sma_fast}, {self.logic.sma_slow})")

        if self.logic.trained_atr_multiplier is not None:
            self.logic.atr_multiplier = self.logic.trained_atr_multiplier
            if self.Signals is not None:
                self.Signals.atr_multiplier = self.logic.trained_atr_multiplier
            applied.append(f"ATR_mult={self.logic.atr_multiplier}")

        print(f"[DEBUG][backtest] Use trained values applied: {', '.join(applied) if applied else 'none available'}")

    def _format_profit(self, profit):
        # Format a numeric profit as a pound amount while keeping the minus sign outside £.
        val = float(profit)
        sign = "-" if val < 0 else ""
        return f"{sign}£{abs(val):.2f}"

    # create the label for each line on the graph
    def _format_label(self, name, portfolio, risk_pct):
        # Combine the strategy name, risk, portfolio profit, and selected year window.
        profit_str = self._format_profit(getattr(portfolio, "profit", 0.0))
        end_year = int(self.logic.end_year) + 1
        return f"{name} | Risk = {risk_pct}% | Profit = {profit_str} | {self.logic.start_year}→{end_year}"

    def data_results(self, series_list, signals, trades, all_trades):
        # series_list: list of plotting dicts per series
        # signals: BUY/SELL signals (dictionary of each algorithm's signals)
        # trades: winning trades + losing trades (dictionary {name: [winning, losing]})
        text_analysis = {}
        for algorithm in series_list:
            name = algorithm.get("algorithm")
            if not name or name.upper() == "SAVINGS" or name not in signals:
                continue

            print(f"[DEBUG][results-analysis] Calculating summary for {name}: plotted_values={len(algorithm.get('y') or [])}, available_signal_values={len(signals.get(name) or [])}")

            portfolio_values = algorithm.get("y") or []

            start_cash = None
            for x in portfolio_values:  # first non-None value
                if x is not None:
                    start_cash = float(x)
                    break

            end_cash = None
            for x in reversed(portfolio_values):  # last non-None value
                if x is not None:
                    end_cash = float(x)
                    break

            if start_cash is not None and end_cash is not None and start_cash != 0:
                profit = end_cash - start_cash
                return_pct = ((end_cash - start_cash) / start_cash) * 100.0
            else:
                print(f"[DEBUG][results-analysis] Cannot calculate profit/return for {name}: first_balance={start_cash}, last_balance={end_cash}")
                profit = 0.0
                return_pct = 0.0

            max_drawdown = 0.0
            peak = 0.0
            for value in portfolio_values:  # max drawdown (%)
                if value is not None:
                    val = float(value)
                    peak = max(peak, val)
                    if peak > 0:
                        drawdown = ((peak - val) / peak) * 100.0
                        max_drawdown = max(drawdown, max_drawdown)

            winning_trades, losing_trades = trades.get(name, [0, 0])
            num_trades = winning_trades + losing_trades
            win_rate = (winning_trades / num_trades) * 100.0 if num_trades > 0 else None

            print(f"[DEBUG][results-analysis] {name} metrics: profit={profit}, return_pct={return_pct}, max_drawdown_pct={max_drawdown}, trade_count={num_trades}, win_rate_pct={win_rate}, wins={winning_trades}, losses={losing_trades}")

            text_analysis[name] = [profit, return_pct, max_drawdown, num_trades, win_rate]

        return text_analysis

    # runs the portfolio calculation given the signals for each algorithm
    def run_portfolio(self):
        # Simulate each strategy, prepare graph series, then emit results to the GUI.
        slippage = 0.001
        print(f"[DEBUG][backtest] Portfolio run started: selected_years={self.logic.start_year}-{self.logic.end_year}, configured_slippage={slippage}")
        self.calculate_signals()

        # base_settings comes from HomeScreen as [fees_enabled, starting_cash, risk_percent].
        starting_cash = float(self.logic.base_settings[1])
        fees = self.logic.base_settings[0]
        risk_pct = float(self.logic.base_settings[2])
        # Portfolio expects risk as a fraction (for example, 10% becomes 0.10).
        risk_decimal = risk_pct / 100.0

        print(f"[DEBUG][backtest] Portfolio parameters: starting_cash={starting_cash}, fees_enabled={fees}, risk_percent={risk_pct}, risk_fraction={risk_decimal}, slippage={slippage}")

        # Run portfolio simulation for each strategy
        self.SMA_portfolio = Portfolio(
            self.CSV.opens, risk_decimal, starting_cash, slippage, fees, self.sma_signals, 1
        )
        self.RSI_portfolio = Portfolio(
            self.CSV.opens, risk_decimal, starting_cash, slippage, fees, self.rsi_signals, int(self.logic.rsi_period)
        )
        self.ATR_portfolio = Portfolio(
            self.CSV.opens, risk_decimal, starting_cash, slippage, fees, self.atr_signals, int(self.logic.atr_period)
        )

        self.trades = {
            "SMA": [self.SMA_portfolio.winning_trades, self.SMA_portfolio.losing_trades],
            "RSI": [self.RSI_portfolio.winning_trades, self.RSI_portfolio.losing_trades],
            "ATR": [self.ATR_portfolio.winning_trades, self.ATR_portfolio.losing_trades],
        }
        print(f"[DEBUG][backtest] Portfolio calculations complete: SMA(end={self.SMA_portfolio.end_cash}, profit={self.SMA_portfolio.profit}, trades={self.trades['SMA']}), RSI(end={self.RSI_portfolio.end_cash}, profit={self.RSI_portfolio.profit}, trades={self.trades['RSI']}), ATR(end={self.ATR_portfolio.end_cash}, profit={self.ATR_portfolio.profit}, trades={self.trades['ATR']})")

        # Quick debug prints to check series lengths line up as expected
        print(f"[DEBUG][backtest] Series length check: SMA_portfolio={len(self.SMA_portfolio.portfolio)}, RSI_portfolio={len(self.RSI_portfolio.portfolio)}, ATR_portfolio={len(self.ATR_portfolio.portfolio)}, CSV_dates={len(self.CSV.dates)}, ATR_period={self.logic.atr_period}, RSI_period={self.logic.rsi_period}")

        # Each PlotData object holds a strategy's calendar x-axis and aligned portfolio y-values.
        SMA_plot = PlotData(self.CSV.dates, 1, self.SMA_portfolio.portfolio, self.CSV.date_format)
        RSI_plot = PlotData(self.CSV.dates, int(self.logic.rsi_period) + 3, self.RSI_portfolio.portfolio, self.CSV.date_format)
        ATR_plot = PlotData(self.CSV.dates, int(self.logic.atr_period), self.ATR_portfolio.portfolio, self.CSV.date_format)
        print(f"[DEBUG][backtest] Plot data prepared: SMA calendar/value lengths={len(SMA_plot.calendar_dates)}/{len(SMA_plot.portfolio_plot)}, RSI={len(RSI_plot.calendar_dates)}/{len(RSI_plot.portfolio_plot)}, ATR={len(ATR_plot.calendar_dates)}/{len(ATR_plot.portfolio_plot)}")

        savings_series = SMA_plot.build_savings_series(
            starting_cash, self.logic.start_year, self.logic.end_year, SMA_plot.calendar_dates
        )

        plottting_data = [
            {
                "x": SMA_plot.calendar_dates,
                "y": SMA_plot.portfolio_plot,
                "label": self._format_label("SMA", self.SMA_portfolio, risk_pct),
                "color": "#4CAF50",
                "tick_indices": SMA_plot.year_tick_indices,
                "algorithm": "SMA",
            },
            {
                "x": RSI_plot.calendar_dates,
                "y": RSI_plot.portfolio_plot,
                "label": self._format_label("RSI", self.RSI_portfolio, risk_pct),
                "color": "#AFAA4C",
                "tick_indices": RSI_plot.year_tick_indices,
                "algorithm": "RSI",
            },
            {
                "x": ATR_plot.calendar_dates,
                "y": ATR_plot.portfolio_plot,
                "label": self._format_label("ATR", self.ATR_portfolio, risk_pct),
                "color": "#494394",
                "tick_indices": ATR_plot.year_tick_indices,
                "algorithm": "ATR",
            },
            {
                "x": savings_series["x"],
                "y": savings_series["y"],
                "label": savings_series["label"],
                "color": "#888888",
                "algorithm": "SAVINGS",
            },
        ]
        all_trades = {"ATR": self.atr_signals}

        results_data = self.data_results(plottting_data, self.all_signals, self.trades, self)

        print(f"[DEBUG][backtest] Savings benchmark balances: {savings_series['y']}")
        # Unlock the results button and push the plotted series to the results screen
        print(f"[DEBUG][backtest] Emitting completed results: plotted_series={len(plottting_data)}, analyzed_strategies={len(results_data)}, result_names={[item.get('algorithm') for item in plottting_data]}")
        self.ready_to_results.emit()
        self.results_ready.emit([plottting_data, results_data])