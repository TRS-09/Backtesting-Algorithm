import sys
from PySide6.QtWidgets import QApplication, QStackedWidget

# Import your GUI screens
from GUI.home import HomeScreen
from GUI.results import Results
from GUI.settings import SettingsScreen
from GUI.upload_file import loadCSV
from GUI.info import InfoScreen

# Import the Logic handler
from Logic.resultsdata import RecieveData,BacktestRun

app = QApplication(sys.argv)
print("[DEBUG][main] Qt application created; constructing screens and backtest state")

stack = QStackedWidget()
stack.setStyleSheet("background-color: #323232;")

# 1. Instantiate GUI screens AND Logic handler(the results calculator)
home = HomeScreen()
setting = SettingsScreen()
csvscreen = loadCSV ()
results = Results()
info = InfoScreen()
logic_handler = RecieveData()  #Instantiates resultsdata to recieve data from the gui screens 
print("[DEBUG][main] Home, settings, CSV, results, info screens and RecieveData handler instantiated")

stack.addWidget(home)  # index 0
stack.addWidget(setting)  # index 1
stack.addWidget(csvscreen)  # index 2
stack.addWidget(results)  # index 3
stack.addWidget(info) #index 4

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

#connect signals from resultsdata to home.py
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

#send the results to the results graph screen
Backtest1.results_ready.connect(results.update_graph) #emits plotting_data, a list containing all the x,y values to plot onto the graph. [{RSI dict},{SMA dict}...]
Backtest1.ready_to_results.connect(home.set_results_button_green)

stack.show()
print("[DEBUG][main] Main window shown; entering Qt event loop")
sys.exit(app.exec()) 
