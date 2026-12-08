from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


class SettingsScreen(QWidget):
  go_home = Signal()
  settings_applied = Signal(dict)
  optimise_rsi = Signal(bool)
  optimise_sma = Signal(bool)
  optimise_atr = Signal(bool)

  def __init__(self):
    super().__init__()

    # Assemble the settings screen, with indicator cards in a scroll area.
    # Main outer layout
    layout = QVBoxLayout()
    layout.setSpacing(15)
    layout.setContentsMargins(40, 20, 40, 20)

    # 1. Fixed Top Bar
    top_bar = QHBoxLayout()

    self.back_btn = self.build_back_button()
    top_bar.addWidget(self.back_btn)

    title_label = self.build_title()
    top_bar.addWidget(title_label, stretch=1)

    spacer = QWidget()
    spacer.setFixedWidth(100)
    top_bar.addWidget(spacer)

    layout.addLayout(top_bar)
    layout.addWidget(self.build_divider())

    # 2. Scrollable Middle Area for Settings Cards
    scroll_area = QScrollArea()
    scroll_area.setWidgetResizable(True)
    scroll_area.setStyleSheet("""
            QScrollArea {
                border: none;
                background-color: transparent;
            }
            QScrollBar:vertical {
                background: #2b2b2b;
                width: 8px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #555;
                min-height: 20px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #777;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

    # Container widget inside scroll area
    scroll_content = QWidget()
    scroll_content.setStyleSheet("background-color: transparent;")
    scroll_layout = QVBoxLayout(scroll_content)
    scroll_layout.setSpacing(15)
    scroll_layout.setContentsMargins(0, 0, 10, 0)

    scroll_layout.addWidget(self.build_rsi_box())
    scroll_layout.addWidget(self.build_ema_box())
    scroll_layout.addWidget(self.build_atr_box())
    scroll_layout.addStretch()

    scroll_area.setWidget(scroll_content)
    layout.addWidget(scroll_area, stretch=1)

    # 3. Fixed Bottom Action Bar
    layout.addWidget(self.build_divider())

    bottom_buttons = QHBoxLayout()
    bottom_buttons.setAlignment(Qt.AlignLeft)

    self.apply_btn = self.build_run_button()
    bottom_buttons.addWidget(self.apply_btn)

    layout.addLayout(bottom_buttons)

    self.setLayout(layout)

  # ------------------------------------------------------------
  # UI Builders & Shared Styles
  # ------------------------------------------------------------

  def build_back_button(self):
    # Return a button that emits the signal to return home.
    btn = QPushButton("← Back")
    btn.setFixedWidth(100)
    btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 16px;
                padding: 6px 0px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
    btn.clicked.connect(self.go_home.emit)
    return btn

  def build_title(self):
    # Return the centered heading for this screen.
    label = QLabel("Strategy Settings")
    label.setStyleSheet("color: white;")
    label.setFont(QFont("Arial", 24, QFont.Bold))
    label.setAlignment(Qt.AlignCenter)
    return label

  def build_divider(self):
    # Return a horizontal separator for the screen layout.
    line = QFrame()
    line.setFrameShape(QFrame.HLine)
    line.setStyleSheet("color: #444;")
    return line

  def get_combo_style(self):
    # Provide the shared dark style used by each dropdown.
    return """
            QComboBox {
                background-color: #2b2b2b;
                color: white;
                font-size: 15px;
                padding: 6px 10px;
                border: 1px solid #555;
                border-radius: 6px;
            }
            QComboBox:hover {
                border-color: #888;
            }
            QComboBox:disabled {
                background-color: #222;
                color: #666;
                border-color: #383838;
            }
            QComboBox::drop-down {
                border: none;
                padding-right: 8px;
            }
            QComboBox QAbstractItemView {
                background-color: #2b2b2b;
                color: white;
                selection-background-color: #555;
                border: 1px solid #555;
            }
        """

  def build_optimise_toggle(self, handler):
    # Shared toggle switch styling for indicator optimisation checkboxes.
    toggle = QCheckBox()
    toggle.setChecked(False)
    toggle.setStyleSheet("""
            QCheckBox {
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 44px;
                height: 24px;
                border-radius: 12px;
                background-color: #444;
                border: 1px solid #666;
            }
            QCheckBox::indicator:checked {
                background-color: #388238;
                border: 1px solid #45a045;
            }
            QCheckBox::indicator:unchecked:hover,
            QCheckBox::indicator:checked:hover {
                border-color: #999;
            }
        """)
    toggle.toggled.connect(handler)
    return toggle

  # -----------------------------
  # RSI Settings Box
  # -----------------------------
  def build_rsi_box(self):
    # Build the RSI controls and store them on self for later collection.
    frame = QFrame()
    frame.setStyleSheet("""
            QFrame {
                background-color: #2b2b2b;
                border: 1px solid #444;
                border-radius: 8px;
                padding: 10px;
            }
        """)
    box = QVBoxLayout(frame)
    box.setSpacing(10)

    label = QLabel("RSI Settings")
    label.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
    box.addWidget(label)

    # Overbought row
    row = QHBoxLayout()
    over_lbl = QLabel(
        'Overbought: <span style="color: #888; font-size: 13px;">Threshold'
        " indicating the asset may be overvalued.</span>"
    )
    over_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.rsi_over_box = QComboBox()
    self.rsi_over_box.setFixedWidth(140)
    self.rsi_over_box.addItems([str(i) for i in range(50, 105, 5)])
    self.rsi_over_box.setCurrentText("70")
    self.rsi_over_box.setStyleSheet(self.get_combo_style())

    row.addWidget(over_lbl, stretch=1)
    row.addWidget(self.rsi_over_box)
    box.addLayout(row)

    # Oversold row
    row3 = QHBoxLayout()
    oversold_lbl = QLabel(
        'Oversold: <span style="color: #888; font-size: 13px;">Threshold'
        " indicating the asset may be undervalued.</span>"
    )
    oversold_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.rsi_oversold_box = QComboBox()
    self.rsi_oversold_box.setFixedWidth(140)
    self.rsi_oversold_box.addItems([str(i) for i in range(5, 55, 5)])
    self.rsi_oversold_box.setCurrentText("30")
    self.rsi_oversold_box.setStyleSheet(self.get_combo_style())

    row3.addWidget(oversold_lbl, stretch=1)
    row3.addWidget(self.rsi_oversold_box)
    box.addLayout(row3)

    # optimise_rsi toggle row
    row_opt = QHBoxLayout()
    opt_lbl = QLabel(
        'Optimise RSI: <span style="color: #888; font-size: 13px;">Disable'
        " manual overbought and oversold selection.</span>"
    )
    opt_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.optimise_rsi_toggle = self.build_optimise_toggle(
        self._on_optimise_rsi_toggled
    )

    row_opt.addWidget(opt_lbl, stretch=1)
    row_opt.addWidget(self.optimise_rsi_toggle)
    box.addLayout(row_opt)

    # RSI Period row
    row_period = QHBoxLayout()
    period_lbl = QLabel(
        'RSI Period: <span style="color: #888; font-size: 13px;">Number of'
        " candles used to calculate RSI.</span>"
    )
    period_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.rsi_period_box = QComboBox()
    self.rsi_period_box.setFixedWidth(140)
    self.rsi_period_box.addItems(["7", "14", "21", "28", "50"])
    self.rsi_period_box.setCurrentText("14")
    self.rsi_period_box.setStyleSheet(self.get_combo_style())

    row_period.addWidget(period_lbl, stretch=1)
    row_period.addWidget(self.rsi_period_box)
    box.addLayout(row_period)

    return frame

  def _on_optimise_rsi_toggled(self, checked: bool):
    # Disable manual overbought and oversold inputs when optimise_rsi is on.
    allow_manual = not checked
    self.rsi_over_box.setEnabled(allow_manual)
    self.rsi_oversold_box.setEnabled(allow_manual)
    self.optimise_rsi.emit(checked)

  # -----------------------------
  # EMA/SMA Settings Box
  # -----------------------------
  def build_ema_box(self):
    # Build the fast, slow, and minimum-day SMA dropdowns.
    frame = QFrame()
    frame.setStyleSheet("""
            QFrame {
                background-color: #2b2b2b;
                border: 1px solid #444;
                border-radius: 8px;
                padding: 10px;
            }
        """)
    box = QVBoxLayout(frame)
    box.setSpacing(10)

    label = QLabel("SMA Settings")
    label.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
    box.addWidget(label)

    # Fast MA row
    row_fast = QHBoxLayout()
    fast_lbl = QLabel(
        'Fast MA: <span style="color: #888; font-size: 13px;">Shorter moving'
        " average for quick trend reactions.</span>"
    )
    fast_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.sma_fast_box = QComboBox()
    self.sma_fast_box.setFixedWidth(140)
    self.sma_fast_box.addItems([str(i) for i in range(5, 31, 5)])
    self.sma_fast_box.setCurrentText("10")
    self.sma_fast_box.setStyleSheet(self.get_combo_style())

    row_fast.addWidget(fast_lbl, stretch=1)
    row_fast.addWidget(self.sma_fast_box)
    box.addLayout(row_fast)

    # Slow MA row
    row_slow = QHBoxLayout()
    slow_lbl = QLabel(
        'Slow MA: <span style="color: #888; font-size: 13px;">Longer moving'
        " average for overall trend direction.</span>"
    )
    slow_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.sma_slow_box = QComboBox()
    self.sma_slow_box.setFixedWidth(140)
    self.sma_slow_box.addItems([str(i) for i in range(20, 101, 10)])
    self.sma_slow_box.setCurrentText("30")
    self.sma_slow_box.setStyleSheet(self.get_combo_style())

    row_slow.addWidget(slow_lbl, stretch=1)
    row_slow.addWidget(self.sma_slow_box)
    box.addLayout(row_slow)

    # Minimum days row
    row_min = QHBoxLayout()
    min_lbl = QLabel(
        'Minimum Days: <span style="color: #888; font-size: 13px;">Required'
        " historical window before signals trigger.</span>"
    )
    min_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.sma_min_box = QComboBox()
    self.sma_min_box.setFixedWidth(140)
    self.sma_min_box.addItems(["5", "10", "14", "20", "30"])
    self.sma_min_box.setCurrentText("14")
    self.sma_min_box.setStyleSheet(self.get_combo_style())

    row_min.addWidget(min_lbl, stretch=1)
    row_min.addWidget(self.sma_min_box)
    box.addLayout(row_min)

    # optimise_sma toggle row
    row_opt_sma = QHBoxLayout()
    opt_sma_lbl = QLabel(
        'Optimise SMA: <span style="color: #888; font-size: 13px;">Disable'
        " manual fast and slow MA selection.</span>"
    )
    opt_sma_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.optimise_sma_toggle = self.build_optimise_toggle(
        self._on_optimise_sma_toggled
    )

    row_opt_sma.addWidget(opt_sma_lbl, stretch=1)
    row_opt_sma.addWidget(self.optimise_sma_toggle)
    box.addLayout(row_opt_sma)

    return frame

  def _on_optimise_sma_toggled(self, checked: bool):
    # Disable manual fast and slow MA inputs when optimise_sma is on.
    allow_manual = not checked
    self.sma_fast_box.setEnabled(allow_manual)
    self.sma_slow_box.setEnabled(allow_manual)
    self.optimise_sma.emit(checked)

  # -----------------------------
  # ATR Settings Box
  # -----------------------------
  def build_atr_box(self):
    # Build the ATR period, multiplier, and cooldown dropdowns.
    frame = QFrame()
    frame.setStyleSheet("""
            QFrame {
                background-color: #2b2b2b;
                border: 1px solid #444;
                border-radius: 8px;
                padding: 10px;
            }
        """)
    box = QVBoxLayout(frame)
    box.setSpacing(10)

    label = QLabel("ATR Settings")
    label.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
    box.addWidget(label)

    # ATR Period Row
    row_period = QHBoxLayout()
    period_lbl = QLabel(
        'ATR Period: <span style="color: #888; font-size: 13px;">Lookback'
        " window used to measure market volatility.</span>"
    )
    period_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.atr_period_box = QComboBox()
    self.atr_period_box.setFixedWidth(140)
    self.atr_period_box.addItems(["7", "10", "14", "21", "28"])
    self.atr_period_box.setCurrentText("14")
    self.atr_period_box.setStyleSheet(self.get_combo_style())

    row_period.addWidget(period_lbl, stretch=1)
    row_period.addWidget(self.atr_period_box)
    box.addLayout(row_period)

    # ATR Multiplier Row
    row_mult = QHBoxLayout()
    mult_lbl = QLabel(
        'ATR Multiplier (K-Factor): <span style="color: #888;'
        ' font-size: 13px;">Scales volatility for stop-loss or band'
        " distances.</span>"
    )
    mult_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.atr_mult_box = QComboBox()
    self.atr_mult_box.setFixedWidth(140)
    self.atr_mult_box.addItems(["1.0", "1.25", "1.5", "2.0", "2.5", "3.0"])
    self.atr_mult_box.setCurrentText("1.5")
    self.atr_mult_box.setStyleSheet(self.get_combo_style())

    row_mult.addWidget(mult_lbl, stretch=1)
    row_mult.addWidget(self.atr_mult_box)
    box.addLayout(row_mult)

    # Cooldown Days Row
    row_min = QHBoxLayout()
    cooldown_lbl = QLabel(
        'Minimum Cooldown Days: <span style="color: #888; font-size:'
        ' 13px;">Mandatory waiting period between sequential trades.</span>'
    )
    cooldown_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.atr_cooldown_box = QComboBox()
    self.atr_cooldown_box.setFixedWidth(140)
    self.atr_cooldown_box.addItems(["0", "2", "5", "10", "14"])
    self.atr_cooldown_box.setCurrentText("2")
    self.atr_cooldown_box.setStyleSheet(self.get_combo_style())

    row_min.addWidget(cooldown_lbl, stretch=1)
    row_min.addWidget(self.atr_cooldown_box)
    box.addLayout(row_min)

    # optimise_atr toggle row
    row_opt_atr = QHBoxLayout()
    opt_atr_lbl = QLabel(
        'Optimise ATR: <span style="color: #888; font-size: 13px;">Disable'
        " manual ATR multiplier selection.</span>"
    )
    opt_atr_lbl.setStyleSheet("color: #d0d0d0; font-size: 16px;")

    self.optimise_atr_toggle = self.build_optimise_toggle(
        self._on_optimise_atr_toggled
    )

    row_opt_atr.addWidget(opt_atr_lbl, stretch=1)
    row_opt_atr.addWidget(self.optimise_atr_toggle)
    box.addLayout(row_opt_atr)

    return frame

  def _on_optimise_atr_toggled(self, checked: bool):
    # Disable manual ATR multiplier input when optimise_atr is on.
    allow_manual = not checked
    self.atr_mult_box.setEnabled(allow_manual)
    self.optimise_atr.emit(checked)

  def build_run_button(self):
    # Return the button that submits the currently selected settings.
    run_btn = QPushButton("Apply Settings")
    run_btn.setStyleSheet("""
            QPushButton {
                background-color: #388238;
                color: white;
                font-size: 16px;
                padding: 10px 24px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a045;
            }
        """)
    run_btn.clicked.connect(self.emit_settings)
    return run_btn

  # -----------------------------
  # Collect and Emit Settings
  # -----------------------------
  def emit_settings(self):
    # Read dropdown text into a settings dict and send it to the logic handler.
    settings_data = {
        "optimise_rsi": self.optimise_rsi_toggle.isChecked(),
        "rsi_overbought": self.rsi_over_box.currentText(),
        "rsi_oversold": self.rsi_oversold_box.currentText(),
        "rsi_period": self.rsi_period_box.currentText(),
        "optimise_sma": self.optimise_sma_toggle.isChecked(),
        "sma_fast": self.sma_fast_box.currentText(),
        "sma_slow": self.sma_slow_box.currentText(),
        "sma_min_days": self.sma_min_box.currentText(),
        "optimise_atr": self.optimise_atr_toggle.isChecked(),
        "atr_period": self.atr_period_box.currentText(),
        "atr_multiplier": self.atr_mult_box.currentText(),
        "atr_cooldown": self.atr_cooldown_box.currentText(),
    }

    print(
        "[DEBUG][GUI][settings] Applying indicator configuration:"
        f" {settings_data}"
    )
    self.settings_applied.emit(settings_data)