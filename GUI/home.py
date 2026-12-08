from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)


class HomeScreen(QWidget):
  # Navigation signals
  go_settings = Signal()
  go_CSV = Signal()
  go_results = Signal()
  base_settings = Signal(list)
  run_backtest = Signal()
  go_info = Signal()
  use_trained_values = Signal()

  def __init__(self):
    super().__init__()

    # Assemble the home screen from its reusable layout and control builders.
    # Main layout setup
    layout = QVBoxLayout()
    layout.setSpacing(18)
    layout.setContentsMargins(40, 24, 40, 28)

    # Header section
    layout.addWidget(self.build_title())
    layout.addWidget(self.build_divider())
    layout.addWidget(self.build_welcome_text())
    layout.addSpacing(6)

    # Navigation options
    layout.addLayout(self.build_strategy_row())
    layout.addLayout(self.build_csv_row())
    layout.addLayout(self.build_results_row())

    # Account & Risk Settings panel
    layout.addSpacing(6)
    layout.addWidget(self.build_portfolio_box())
    layout.addWidget(self.build_training_status_box())

    # Action section
    layout.addStretch()
    layout.addLayout(self.build_backtest_row())
    layout.addStretch()

    # Footer section
    layout.addWidget(self.build_bottom_divider())
    layout.addWidget(self.build_version_text())

    self.setLayout(layout)

  # ------------------------------------------------------------
  # UI Builders
  # ------------------------------------------------------------

  def build_title(self):
    # Return the centered heading shown at the top of the home screen.
    title = QLabel("Stock Backtesting Tool")
    title.setStyleSheet("color: white;")
    title.setFont(QFont("Arial", 28, QFont.Bold))
    title.setAlignment(Qt.AlignCenter)
    return title

  def build_divider(self):
    # Return the horizontal line used to separate sections.
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setStyleSheet("color: grey;")
    return line

  def build_welcome_text(self):
    # Return the short instruction displayed below the title.
    welcometxt = QLabel(
        "Welcome! Select an option below to set up your backtest."
    )
    welcometxt.setStyleSheet("color: #d0d0d0; font-size: 18px;")
    welcometxt.setAlignment(Qt.AlignCenter)
    return welcometxt

  def build_strategy_row(self):
    # Build the strategy navigation row and connect its buttons to screen signals.
    row = QHBoxLayout()
    row.setSpacing(20)

    self.strategysettingsbtn = QPushButton("Strategy Settings")
    self.strategysettingsbtn.setFixedWidth(240)
    self.strategysettingsbtn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 20px;
                padding: 20px 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
    self.strategysettingsbtn.clicked.connect(self.go_settings.emit)

    label = QLabel(
        "Alter settings for RSI, MA periods, overbought/oversold levels"
    )
    label.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.info_button = QPushButton("Info")
    self.info_button.setFixedWidth(60)
    self.info_button.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 12px;
                padding: 10px 5px;
                border-radius: 3px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
    self.info_button.clicked.connect(self.go_info.emit)

    row.addWidget(self.strategysettingsbtn)
    row.addWidget(label)
    row.addWidget(self.info_button)

    return row

  def build_csv_row(self):
    # Build the CSV upload navigation row.
    row = QHBoxLayout()
    row.setSpacing(20)

    csv_btn = QPushButton("Enter CSV")
    csv_btn.setFixedWidth(240)
    csv_btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 20px;
                padding: 20px 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
    csv_btn.clicked.connect(self.go_CSV.emit)

    label = QLabel("Input your CSV of choice, then validate it!")
    label.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    row.addWidget(csv_btn)
    row.addWidget(label)

    return row

  def build_results_row(self):
    # Build the results navigation row; the button is enabled visually after a run.
    row = QHBoxLayout()
    row.setSpacing(20)

    self.results_btn = QPushButton("Results")
    self.results_btn.setFixedWidth(240)
    self.results_btn.setStyleSheet("""
            QPushButton {
                background-color: #823838;
                color: white;
                font-size: 20px;
                padding: 20px 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #9E4343;
            }
        """)
    self.results_btn.clicked.connect(self.go_results.emit)

    label = QLabel("See results and visual analysis of backtests")
    label.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    row.addWidget(self.results_btn)
    row.addWidget(label)

    return row

  def build_portfolio_box(self):
    # Build account inputs for fees, starting cash, and risk per trade.
    frame = QFrame()
    frame.setObjectName("PortfolioFrame")
    frame.setStyleSheet("""
            QFrame#PortfolioFrame {
                background-color: #222222;
                border: 1px solid #444444;
                border-radius: 8px;
            }
            QFrame#PortfolioFrame QLabel {
                background-color: transparent;
            }
            QFrame#PortfolioFrame QCheckBox {
                background-color: transparent;
            }
        """)

    main_box = QVBoxLayout(frame)
    main_box.setContentsMargins(20, 12, 20, 12)
    main_box.setSpacing(10)

    header = QLabel("Account & Risk Settings")
    header.setStyleSheet(
        "color: white; font-weight: bold; font-size: 18px; background:"
        " transparent;"
    )
    main_box.addWidget(header)

    controls_row = QHBoxLayout()
    controls_row.setSpacing(35)

    # 1. Checkbox
    self.fees_checkbox = QCheckBox("Include Fees")
    self.fees_checkbox.setChecked(True)
    self.fees_checkbox.setStyleSheet("""
            QCheckBox {
                color: #d0d0d0;
                font-size: 16px;
                spacing: 8px;
                background: transparent;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border: 1px solid #555;
                background-color: #141414;
                border-radius: 4px;
            }
            QCheckBox::indicator:checked {
                background-color: #388238;
                border: 1px solid #45a045;
            }
        """)

    # 2. Initial Cash Input
    cash_layout = QHBoxLayout()
    cash_lbl = QLabel("Initial Cash:")
    cash_lbl.setStyleSheet(
        "color: #d0d0d0; font-size: 16px; background: transparent;"
    )

    self.cash_box = QDoubleSpinBox()
    self.cash_box.setRange(100.0, 10000000.0)
    self.cash_box.setValue(10000.0)
    self.cash_box.setSingleStep(1000.0)
    self.cash_box.setPrefix("$ ")
    self.cash_box.setStyleSheet("""
            QDoubleSpinBox {
                color: white;
                background-color: #141414;
                border: 1px solid #444;
                padding: 6px 10px;
                border-radius: 4px;
                font-size: 15px;
            }
        """)
    cash_layout.addWidget(cash_lbl)
    cash_layout.addWidget(self.cash_box)

    # 3. Risk Percentage Input
    risk_layout = QHBoxLayout()
    risk_lbl = QLabel("Risk per Trade:")
    risk_lbl.setStyleSheet(
        "color: #d0d0d0; font-size: 16px; background: transparent;"
    )

    self.risk_box = QSpinBox()
    self.risk_box.setRange(0, 100)
    self.risk_box.setValue(10)
    self.risk_box.setSuffix("%")
    self.risk_box.setStyleSheet("""
            QSpinBox {
                color: white;
                background-color: #141414;
                border: 1px solid #444;
                padding: 6px 10px;
                border-radius: 4px;
                font-size: 15px;
            }
        """)
    risk_layout.addWidget(risk_lbl)
    risk_layout.addWidget(self.risk_box)

    # 4. Apply Button (UI only)
    self.apply_portfolio_btn = QPushButton("Apply")
    self.apply_portfolio_btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 15px;
                font-weight: bold;
                padding: 6px 18px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
    self.apply_portfolio_btn.clicked.connect(self.base_settings_applied)

    controls_row.addWidget(self.fees_checkbox)
    controls_row.addLayout(cash_layout)
    controls_row.addLayout(risk_layout)
    controls_row.addWidget(self.apply_portfolio_btn)
    controls_row.addStretch()

    main_box.addLayout(controls_row)

    return frame

  def build_training_status_box(self):
    # Compact status row for RSI, SMA, and ATR with a button to use trained values.
    frame = QFrame()
    frame.setObjectName("TrainingStatusFrame")
    frame.setStyleSheet("""
            QFrame#TrainingStatusFrame {
                background-color: #222222;
                border: 1px solid #444444;
                border-radius: 8px;
            }
            QFrame#TrainingStatusFrame QLabel {
                background-color: transparent;
            }
        """)

    row = QHBoxLayout(frame)
    row.setContentsMargins(20, 10, 20, 10)
    row.setSpacing(28)

    self.rsi_status_lbl = QLabel()
    self.sma_status_lbl = QLabel()
    self.atr_status_lbl = QLabel()

    for lbl in (self.rsi_status_lbl, self.sma_status_lbl, self.atr_status_lbl):
      lbl.setStyleSheet("color: #d0d0d0; font-size: 15px;")
      row.addWidget(lbl)

    row.addStretch()

    self.use_trained_btn = QPushButton("Use trained values")
    self.use_trained_btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 14px;
                font-weight: bold;
                padding: 6px 14px;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
    self.use_trained_btn.clicked.connect(self.use_trained_values.emit)
    row.addWidget(self.use_trained_btn)

    self.set_training_status(rsi=False, sma=False, atr=False)
    return frame

  def _format_status_text(self, indicator: str, trained: bool) -> str:
    state = "trained" if trained else "untrained"
    color = "#4CAF50" if trained else "#888888"
    return (
        f'{indicator} - <span style="color: {color};'
        f' font-weight: bold;">{state}</span>'
    )

  def build_backtest_row(self):
    # Build the button that emits the request to start a backtest.
    row = QHBoxLayout()
    row.setAlignment(Qt.AlignCenter)

    self.backtest_btn = QPushButton("Run Backtest")
    self.backtest_btn.setStyleSheet("""
            QPushButton {
                background-color: #823838;
                color: white;
                font-size: 20px;
                font-weight: bold;
                padding: 14px 48px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #9E4343;
            }
        """)
    self.backtest_btn.clicked.connect(self.run_backtest.emit)
    row.addWidget(self.backtest_btn)
    return row

  def build_bottom_divider(self):
    # Return the separator above the footer.
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setStyleSheet("color: grey;")
    return line

  def build_version_text(self):
    # Return the centered app version label.
    version = QLabel("Version 1.0 - Teo Smith")
    version.setStyleSheet("color: #888; font-size: 14px;")
    version.setAlignment(Qt.AlignCenter)
    return version

  # ------------------------------------------------------------
  # State updates
  # ------------------------------------------------------------

  def set_rsi_trained(self, trained: bool):
    self.rsi_status_lbl.setText(self._format_status_text("RSI", bool(trained)))

  def set_sma_trained(self, trained: bool):
    self.sma_status_lbl.setText(self._format_status_text("SMA", bool(trained)))

  def set_atr_trained(self, trained: bool):
    self.atr_status_lbl.setText(self._format_status_text("ATR", bool(trained)))

  def set_training_status(self, rsi: bool, sma: bool, atr: bool):
    self.set_rsi_trained(rsi)
    self.set_sma_trained(sma)
    self.set_atr_trained(atr)

  def updatestrategyButtonColor(self, loaded: bool):
    # Use the CSV-loaded flag to show whether strategy setup is available.
    if loaded:
      self.strategysettingsbtn.setStyleSheet("""
                QPushButton {
                    background-color: #388238;
                    color: white;
                    font-size: 20px;
                    padding: 20px 10px;
                    border-radius: 6px;
                }
                QPushButton:hover {
                    background-color: #45a045;
                }
            """)
      print(
          "[DEBUG][GUI][home] CSV-loaded notification received: loaded=True;"
          " strategy-settings button changed to ready style"
      )
    else:
      self.strategysettingsbtn.setStyleSheet("""
                QPushButton {
                    background-color: #555;
                    color: white;
                    font-size: 20px;
                    padding: 20px 10px;
                    border-radius: 6px;
                }
                QPushButton:hover {
                    background-color: #666;
                }
            """)
      print(
          "[DEBUG][GUI][home] CSV is not loaded; strategy-settings button"
          " returned to its unavailable style"
      )

  def base_settings_applied(self):
    # Send [fees_enabled, starting_cash, risk_percent] from the home screen to the logic handler.
    self.base_settings_list = [
        self.fees_checkbox.isChecked(),
        int(self.cash_box.value()),
        int(self.risk_box.value()),
    ]
    print(
        "[DEBUG][GUI][home] Portfolio settings applied:"
        f" fees_enabled={self.base_settings_list[0]},"
        f" starting_cash={self.base_settings_list[1]},"
        f" risk_percent={self.base_settings_list[2]}"
    )
    self.base_settings.emit(self.base_settings_list)

  def set_backtest_button_green(self):
    # Visually mark the backtest button ready after all required inputs arrive.
    print(
        "[DEBUG][GUI][home] Required inputs are ready; updating Run Backtest"
        " button state"
    )
    self.backtest_btn.setStyleSheet("""
            QPushButton {
                background-color: #3E6B43;
                color: white;
                font-size: 20px;
                font-weight: bold;
                padding: 14px 48px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #4C7F52;
            }
        """)

  def set_results_button_green(self):
    # Visually mark the results button ready after a backtest completes.
    print(
        "[DEBUG][GUI][home] Backtest results are ready; updating Results button"
        " state"
    )
    self.results_btn.setStyleSheet("""
            QPushButton {
                background-color: #3E6B43;
                color: white;
                font-size: 20px;
                padding: 20px 10px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #4C7F52;
            }
        """)