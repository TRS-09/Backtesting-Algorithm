# Simulate trades from signals and return ending cash, curve, and profit.
class Portfolio:
    def __init__(self, opens, risk_percentage, starting_cash, slippage, fees,signals,offset):
        # Save the run inputs, then calculate and store the value curve, profit, and ending balance.
        self.opens = opens
        self.risk_percentage = risk_percentage #expected to be in 0.05 form
        self.starting_cash = starting_cash
        self.slippage = slippage
        self.fees = fees #boolean
        # Run the simulation on creation and store the results
        self.portfolio , self.profit, self.end_cash = self.calculate_portfolio(signals, risk_percentage, starting_cash, opens, offset, slippage, fees)

    # Walk through the signals, trade at each open price, and track account value. + calculate the amount of winning/losing trades
    def calculate_portfolio(self, signals, risk_percentage, starting_cash, opens, offset, slippage, fees_bool):
        # opens and signals are parallel daily data; offset aligns the first signal with its price.
        portfolio = []
        shares_holding = 0
        cash = starting_cash
        fees_val = 2.5 if fees_bool else 0

        winning_trades = 0  # for text data analysis
        losing_trades = 0
        cost = 0.0

        # Only trade days where we have both a signal and a price
        tradable_days = min(len(signals), len(opens) - offset)
        if tradable_days <= 0:
            self.winning_trades = 0
            self.losing_trades = 0
            return [starting_cash], 0.0, starting_cash

        for i in range(tradable_days):
            price = opens[i + offset]
            # The strategy holds either cash or one share position at a time.
            if shares_holding == 0 and signals[i] == "BUY":
                cash_to_spend = cash * risk_percentage
                # Whole shares only
                shares_holding = int(cash_to_spend // price)
                if shares_holding > 0:
                    # slippage is 0.1%
                    cost = (shares_holding * price * (1 + slippage)) + fees_val
                    cash -= cost
            elif shares_holding > 0 and signals[i] == "SELL":
                # slippage is 0.1%
                proceeds = (shares_holding * price * (1 - slippage)) - fees_val
                cash += proceeds
                if proceeds > cost:
                    winning_trades += 1
                else:
                    losing_trades += 1
                cost = 0.0
                shares_holding = 0
            # Record total value (cash plus shares at today's price)
            portfolio.append(cash + shares_holding * price)

        self.winning_trades = winning_trades
        self.losing_trades = losing_trades

        end_cash = portfolio[-1] if portfolio else starting_cash
        profit = end_cash - starting_cash

        print("Portfolio - ",portfolio[10:30]) #log some sample portfolio values to the console
        return portfolio, profit, end_cash