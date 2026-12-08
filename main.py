import sys
from PySide6.QtWidgets import QApplication, QStackedWidget

# Import your GUI screens
from GUI.home import HomeScreen
from GUI.results import Results
from GUI.settings import SettingsScreen
from GUI.upload_file import loadCSV
from GUI.info import InfoScreen

# Import the Logic handler
from Logic.resultsdata import RecieveData, BacktestRun

# results saving
import os
import tempfile
from html import escape
from PySide6.QtCore import QMarginsF
from PySide6.QtGui import QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrinter

# filename seconds
from datetime import datetime

print("----------------------------------------------------------------------------------------------")
app = QApplication(sys.argv)
print("[DEBUG][main] Qt application created; constructing screens and backtest state")

stack = QStackedWidget()
stack.setStyleSheet("background-color: #323232;")

# 1. Instantiate GUI screens AND Logic handler(the results calculator)
home = HomeScreen()
setting = SettingsScreen()
csvscreen = loadCSV()
results = Results()
info = InfoScreen()
logic_handler = RecieveData()  # Instantiates resultsdata to recieve data from the gui screens
print("[DEBUG][main] Home, settings, CSV, results, info screens and RecieveData handler instantiated")

stack.addWidget(home)  # index 0
stack.addWidget(setting)  # index 1
stack.addWidget(csvscreen)  # index 2
stack.addWidget(results)  # index 3
stack.addWidget(info)  # index 4

# Navigation
home.go_settings.connect(lambda: stack.setCurrentIndex(1))
home.go_CSV.connect(lambda: stack.setCurrentIndex(2))
home.go_results.connect(lambda: stack.setCurrentIndex(3))
home.go_info.connect(lambda: stack.setCurrentIndex(4))

setting.go_home.connect(lambda: stack.setCurrentIndex(0))

csvscreen.go_home.connect(lambda: stack.setCurrentIndex(0))
csvscreen.go_settings.connect(lambda: stack.setCurrentIndex(1))

results.go_home.connect(lambda: stack.setCurrentIndex(0))

info.go_home.connect(lambda: stack.setCurrentIndex(0))


# CSV → HomeScreen button update
csvscreen.csv_loaded.connect(home.updatestrategyButtonColor)

# Connect signals from GUI to results data
setting.settings_applied.connect(logic_handler.recieve_settings)
csvscreen.years_applied.connect(logic_handler.recieve_years)
csvscreen.file_path_got.connect(logic_handler.receive_file)
csvscreen.columns_validated.connect(logic_handler.recieve_columns)
home.base_settings.connect(logic_handler.recieve_base_settings)

# connect signals from resultsdata to home.py
logic_handler.ready_to_backtest.connect(home.set_backtest_button_green)

def run_portfolio_if_ready():
    # Start a backtest only after RecieveData has all required inputs from the screens.
    print("[DEBUG][main] Run Backtest requested; checking required input state")
    if logic_handler.ready():
        print(f"[DEBUG][main] Required inputs are present; starting portfolio run for file={logic_handler.file!r}, years={logic_handler.start_year}-{logic_handler.end_year}")
        Backtest1.run_portfolio()
    else:
        print(f"[DEBUG][main] Backtest not started; incomplete inputs: settings={logic_handler.settings_present}, years={logic_handler.years_present}, file={logic_handler.file_present}, base_settings={logic_handler.base_settings_present}")

Backtest1 = BacktestRun(logic_handler)
home.run_backtest.connect(run_portfolio_if_ready)

# send the results to the results graph screen
Backtest1.results_ready.connect(results.update_graph)  # emits plotting_data, a list containing all the x,y values to plot onto the graph. [{RSI dict},{SMA dict}...]
Backtest1.ready_to_results.connect(home.set_results_button_green)

# once the algorithm has been optimised, signal is emmited and then changes the trained value to be true
Backtest1.RSI_optimised.connect(lambda: home.set_rsi_trained(True))
Backtest1.SMA_optimised.connect(lambda: home.set_sma_trained(True))
Backtest1.ATR_optimised.connect(lambda: home.set_atr_trained(True))

# use the trained values (previous values)
home.use_trained_values.connect(Backtest1.use_trained_values)


# call the backtest saving function
file_name = "Backtest_Report_" + str(datetime.now().strftime("%S%f")) + ".pdf"
downloads_pdf = os.path.join(os.path.expanduser("~"), "Downloads", file_name)
results.save_results.connect(
    lambda: save_backtest_pdf(downloads_pdf, results.fig, logic_handler, results.text_analysis)
)

# optimise algorithms signal recieving
setting.optimise_rsi.connect(Backtest1.recieve_optimise_RSI)
setting.optimise_sma.connect(Backtest1.recieve_optimise_SMA)
setting.optimise_atr.connect(Backtest1.recieve_optimise_ATR)


# ------------------------------------------------------------
# Results saver
# ------------------------------------------------------------
def save_backtest_pdf(file_path: str, fig, logic, text_analysis: dict):
    """Export the current backtest chart, run settings, and strategy metrics to a PDF."""
    # Read the account settings defensively so the report can still be built
    # when some of the GUI values have not been supplied.
    fees_enabled = bool(logic.base_settings[0]) if len(logic.base_settings) > 0 else False
    starting_cash = float(logic.base_settings[1]) if len(logic.base_settings) > 1 else 0.0
    risk_pct = float(logic.base_settings[2]) if len(logic.base_settings) > 2 else 0.0

    # Prepare the selected date window and source filename for display in the report.
    end_display = int(logic.end_year) + 1 if logic.end_year is not None else "N/A"
    file_name = os.path.basename(logic.file) if logic.file else "N/A"

    # Collect the run configuration into rows, escaping the filename before
    # inserting it into the HTML document.
    settings_rows = {
        "Dataset File": escape(file_name),
        "Date Window": f"{logic.start_year} → {end_display}",
        "Starting Cash": f"£{starting_cash:,.2f}",
        "Risk Per Trade": f"{risk_pct:.1f}%",
        "Trading Fees (£2.50 / trade)": "Enabled" if fees_enabled else "Disabled",
        "Slippage": "0.10%",
        "SMA Settings": f"Fast: {logic.sma_fast}, Slow: {logic.sma_slow}, Min Days: {logic.sma_min_days}",
        "RSI Settings": f"Period: {logic.rsi_period}, Oversold: {logic.rsi_oversold}, Overbought: {logic.rsi_overbought}",
        "ATR Settings": f"Period: {logic.atr_period}, Multiplier: {logic.atr_multiplier}, Cooldown: {logic.atr_cooldown}",
    }
    rows_html = "".join(
        f"<tr><td><b>{k}</b></td><td>{v}</td></tr>" for k, v in settings_rows.items()
    )

    # Format each strategy's summary metrics as a separate report card.
    analysis_blocks = []
    for name, metrics in text_analysis.items():
        profit, return_pct, max_drawdown, num_trades, win_rate = metrics

        p_val = float(profit)
        p_sign = "+" if p_val > 0 else ("-" if p_val < 0 else "")
        profit_str = f"{p_sign}£{abs(p_val):,.2f}"

        r_val = float(return_pct)
        r_sign = "+" if r_val > 0 else ""
        return_str = f"{r_sign}{r_val:.2f}%"

        dd_str = f"-{abs(float(max_drawdown)):.2f}%"
        win_str = f"{float(win_rate):.1f}%" if win_rate is not None else "N/A"

        # Escape the strategy name so it is safe to place in the HTML markup.
        analysis_blocks.append(
            f"""
            <div style="margin-bottom: 14px; padding: 10px; border: 1px solid #ccc; border-radius: 4px;">
                <h3 style="margin: 0 0 6px 0;">{escape(str(name))}</h3>
                <p style="margin: 2px 0;"><b>Net Profit:</b> {profit_str} ({return_str})</p>
                <p style="margin: 2px 0;"><b>Max Drawdown:</b> {dd_str}</p>
                <p style="margin: 2px 0;"><b>Trades:</b> {int(num_trades)} | <b>Win Rate:</b> {win_str}</p>
            </div>
            """
        )

    # Save the chart to a temporary image because QTextDocument embeds images
    # through a file URL when printing the report.
    tmp_file = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    tmp_path = tmp_file.name
    tmp_file.close()

    try:
        # Render the Matplotlib figure and create a local URL for the HTML image.
        fig.savefig(tmp_path, format="png", dpi=200, bbox_inches="tight", facecolor=fig.get_facecolor())
        img_uri = f"file:///{tmp_path.replace(os.sep, '/').lstrip('/')}"

        # Assemble the report body from the settings table, chart, and metric cards.
        html = f"""
        <html>
        <body style="font-family: Arial, sans-serif; color: #111; margin: 20px;">
            <h1 style="margin-bottom: 4px;">Backtest Report</h1>
            <p style="color: #555; margin-top: 0;">Strategy Performance &amp; Run Parameters</p>

            <h2>Run Settings</h2>
            <table border="1" cellspacing="0" cellpadding="6" style="border-collapse: collapse; width: 100%;">
                {rows_html}
            </table>

            <h2>Portfolio Performance</h2>
            <div style="text-align: center; margin: 12px 0;">
                <img src="{img_uri}" width= "530" />
            </div>

            <h2>Strategy Analysis</h2>
            <div>{''.join(analysis_blocks)}</div>
        </body>
        </html>
        """

        # Configure an A4 portrait PDF with 15 mm margins at high resolution.
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(file_path)
        printer.setPageLayout(
            QPageLayout(
                QPageSize(QPageSize.PageSizeId.A4),
                QPageLayout.Orientation.Portrait,
                QMarginsF(15, 15, 15, 15),
            )
        )

        # Convert the HTML report to the configured PDF output file.
        doc = QTextDocument()
        doc.setHtml(html)
        doc.print_(printer)
        print("[DEBUG][GUI][main] Saved file:" + str(downloads_pdf))
    finally:
        # Remove the temporary chart image even if PDF generation raises an error.
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


stack.show()
print("[DEBUG][main] Main window shown; entering Qt event loop")
sys.exit(app.exec())