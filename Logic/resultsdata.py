from datetime import datetime, timedelta
from PySide6.QtCore import QObject, Signal

from Logic.csv_processing import ProcessCSV
from Logic.calculate_signals import IndicatorCalculator
from Logic.portfolio import Portfolio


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

    def plotting_dates(self, dates):
        # Expand the CSV trading dates with calendar dates for weekends and other market closures.
        # Expects trading dates in YYYY-MM-DD format, ascending
        if not dates:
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
        return dates_plt

    def graph_plot_values(self, dates, portfolio_values, delay):
        # Align the portfolio values with calendar_dates, carrying balances over closed days.
        # Line up the start of the plotted series with where the strategy actually starts
        if not self.calendar_dates or not dates or not portfolio_values:
            return []

        offset = self.find_offset(self.calendar_dates, dates, delay)
        new_portfolio_values = [None] * offset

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

        return new_portfolio_values

    def find_offset(self, plting_dates, dates, delay):
        # Return the calendar index of the first trading date represented by the portfolio.
        # Find where the trading day at `delay` lands in the full calendar date list
        if not dates or not plting_dates:
            return 0

        safe_delay = min(delay, len(dates) - 1)
        trade_date = dates[safe_delay]

        for idx, cal_day in enumerate(plting_dates):
            if cal_day == trade_date:
                return idx

        return 0

    def build_year_tick_indices(self, calendar_dates):
        # Return calendar-list positions where the displayed year changes.
        # Grab the index each time the year changes so x-axis ticks stay readable
        if not calendar_dates:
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

        return tick_indices

    def build_savings_series(self, starting_cash, start_year, end_year, calendar_dates, rate=0.05):
        # Build benchmark points at year ticks; x_values are calendar indices and y_values are balances.
        x_values = [0]
        y_values = [starting_cash]  
        print("starting cash: ",starting_cash)

        for i in range(len(self.year_tick_indices)-1):
            initial_tick = datetime.strptime(calendar_dates[self.year_tick_indices[i]], self.format).date()
            next_tick = datetime.strptime(calendar_dates[self.year_tick_indices[i+1]], self.format).date() 

            print(calendar_dates[self.year_tick_indices[i]],calendar_dates[self.year_tick_indices[i+1]])

            # Compound by the actual elapsed days between consecutive calendar ticks.
            gap = (next_tick-initial_tick).days
            print("gap: ",gap)

            x_values.append(self.year_tick_indices[i+1])
            y_values.append(y_values[i] * ((rate+1)**(gap/365)))

        print("savings series y values: ",y_values)


        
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

    def ready(self):
        # Only ready once file, years, indicator settings, and base settings are all in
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
        print("Start/End years recorded", self.start_year, self.end_year, "(resultsdata.py)")
        self.years_present = True
        if self.ready():
            self.ready_to_backtest.emit()

    def receive_file(self, input_file: str):
        # Store the selected CSV path from the upload screen.
        self.file = input_file
        self.file_present = True
        print("File Recorded", self.file, "(resultsdata.py)")
        if self.ready():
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

        print("Settings recorded", self.settings, "(resultsdata.py)")
        self.settings_present = True
        if self.ready():
            self.ready_to_backtest.emit()

    def recieve_columns(self, columns_present: list):
        # Store the detected CSV columns sent after validation.
        self.columns_present = columns_present
        print("Recieved columns:", self.columns_present, "(resultsdata.py)")
        if self.ready():
            self.ready_to_backtest.emit()

    def recieve_base_settings(self, base_settings: list):
        # Store the home screen's [fees_enabled, starting_cash, risk_percent] values.
        self.base_settings = base_settings
        self.base_settings_present = True
        print("Recieved base settings: ", self.base_settings, "(resultsdata.py)")
        if self.ready():
            self.ready_to_backtest.emit()


class BacktestRun(QObject):

    results_ready = Signal(list)
    ready_to_results = Signal()

    def __init__(self, logic_handler):
        super().__init__()
        # Keep the input-state object; calculate_signals fills CSV and strategy data for a run.
        self.logic = logic_handler
        self.CSV = None

    def calculate_signals(self):
        # Load the selected CSV window, then calculate SMA, RSI, and ATR signal lists.
        # Load and validate the CSV for the chosen year window first
        self.CSV = ProcessCSV(self.logic.file)
        if not self.CSV.fatalerror:
            self.CSV.load_price_data(self.logic.start_year, self.logic.end_year)
        else:
            raise(ValueError, "fatal error in the CSV")

        # Generate signals for all three strategies
        self.Signals = IndicatorCalculator(
            self.CSV.closes, self.CSV.dates, self.CSV.lows, self.CSV.highs,
            self.logic.rsi_overbought, self.logic.rsi_oversold, self.logic.rsi_period,
            self.logic.sma_fast, self.logic.sma_slow, self.logic.sma_min_days,
            self.logic.atr_period, self.logic.atr_multiplier, self.logic.atr_cooldown
        )

        self.sma_signals = self.Signals.moving_average()
        self.rsi_signals = self.Signals.RSI_signals()
        self.atr_signals = self.Signals.ATR_signals()

        self.all_signals = {"SMA":self.Signals.moving_average(),"RSI":self.Signals.RSI_signals(),"ATR":self.Signals.ATR_signals()} #used for calculating the text analysis (results.py)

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


    def data_results(self, series_list, signals, trades,all_trades):
        # series_list: list of plotting dicts per series
        # signals: BUY/SELL signals (dictionary of each algorithm's signals)
        # trades: winning trades + losing trades (dictionary {name: [winning, losing]})
        text_analysis = {}
        for algorithm in series_list:
            name = algorithm.get("algorithm")
            if not name or name.upper() == "SAVINGS" or name not in signals:
                continue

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
                print("Start cash or end cash returned None")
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
            num_trades = len()
            win_rate = (winning_trades / num_trades) * 100.0 if num_trades > 0 else None

            print(profit, return_pct, max_drawdown, num_trades, win_rate, name)

            text_analysis[name] = [profit, return_pct, max_drawdown, num_trades, win_rate]

        return text_analysis

    # runs the portfolio calculation given the signals for each algorithm
    def run_portfolio(self):
        # Simulate each strategy, prepare graph series, then emit results to the GUI.
        slippage = 0.001
        self.calculate_signals()

        # base_settings comes from HomeScreen as [fees_enabled, starting_cash, risk_percent].
        starting_cash = float(self.logic.base_settings[1])
        fees = self.logic.base_settings[0]
        risk_pct = float(self.logic.base_settings[2])
        # Portfolio expects risk as a fraction (for example, 10% becomes 0.10).
        risk_decimal = risk_pct / 100.0

        print("risk percentage: ",risk_decimal)

        # Run portfolio simulation for each strategy
        self.SMA_portfolio = Portfolio(
            self.CSV.opens, risk_decimal, starting_cash,slippage , fees,self.sma_signals, 1
        )
        self.RSI_portfolio = Portfolio(
            self.CSV.opens, risk_decimal, starting_cash,slippage , fees, self.rsi_signals, int(self.logic.rsi_period)
        )
        self.ATR_portfolio = Portfolio(
            self.CSV.opens, risk_decimal, starting_cash,slippage , fees, self.atr_signals, int(self.logic.atr_period)
        )

        self.trades = {"SMA":[self.SMA_portfolio.winning_trades,self.SMA_portfolio.losing_trades],"RSI":[self.RSI_portfolio.winning_trades,self.RSI_portfolio.losing_trades],"ATR":[self.ATR_portfolio.winning_trades,self.ATR_portfolio.losing_trades]}

        # Quick debug prints to check series lengths line up as expected
        print("SMA portfolio length:", len(self.SMA_portfolio.portfolio))
        print("RSI portfolio length:", len(self.RSI_portfolio.portfolio))
        print("ATR portfolio length:", len(self.ATR_portfolio.portfolio))
        print("CSV dates length:", len(self.CSV.dates))
        print(self.logic.atr_period, self.logic.rsi_period)

        # Each PlotData object holds a strategy's calendar x-axis and aligned portfolio y-values.
        SMA_plot = PlotData(self.CSV.dates, 1, self.SMA_portfolio.portfolio, self.CSV.date_format)
        RSI_plot = PlotData(self.CSV.dates, int(self.logic.rsi_period) + 3, self.RSI_portfolio.portfolio, self.CSV.date_format)
        ATR_plot = PlotData(self.CSV.dates, int(self.logic.atr_period), self.ATR_portfolio.portfolio, self.CSV.date_format)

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
        all_trades = {"ATR":self.atr_signals}

        results_data = self.data_results(plottting_data,self.all_signals,self.trades,self)
        
        print(RSI_plot.portfolio_plot)
        print(savings_series["y"])
        # Unlock the results button and push the plotted series to the results screen
        self.ready_to_results.emit()
        self.results_ready.emit([plottting_data,results_data])

    