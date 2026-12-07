from Logic.csv_processing import ProcessCSV
from PySide6.QtCore import QTimer, Signal, Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class loadCSV(QWidget):
    # Navigation & Data signals
    go_home = Signal()
    csv_loaded = Signal(bool)
    go_settings = Signal()
    years_applied = Signal(list)  # To send a list to main, resultsdata, containing [start_year, end_year]
    file_path_got = Signal(str)
    columns_validated = Signal(list)  # Send the list of columns detected on the file

    def __init__(self):
        super().__init__()

        # Set up file-selection state and assemble the upload screen.
        # State variables
        self.file_path = None
        self.CSV = None
        self.start_year = None
        self.end_year = None

        # Main layout setup
        main = QVBoxLayout()
        main.setSpacing(30)
        main.setContentsMargins(40, 30, 40, 40)

        # Top bar with back button, centered title, and a dummy spacer to keep alignment true
        top_bar = QHBoxLayout()

        self.back_btn = self.build_back_button()
        top_bar.addWidget(self.back_btn)

        title_label = self.build_title()
        top_bar.addWidget(title_label, stretch=1)

        spacer = QWidget()
        spacer.setFixedWidth(100)
        top_bar.addWidget(spacer)

        main.addLayout(top_bar)
        main.addWidget(self.build_divider())
        main.addWidget(self.build_dragndrop())
        main.addWidget(self.build_browse_button())

        # Selected file & detected columns info
        main.addWidget(self.build_file_panel())
        main.addWidget(self.build_columns_panel())

        # Container for start/end year dropdowns & apply button (built dynamically post-load)
        self.year_area = QWidget()
        self.year_layout = QVBoxLayout()
        self.year_area.setLayout(self.year_layout)
        main.addWidget(self.year_area)

        # Bottom action buttons
        main.addStretch()
        main.addWidget(self.build_divider())

        bottom_buttons = QHBoxLayout()
        bottom_buttons.setAlignment(Qt.AlignLeft)
        bottom_buttons.setSpacing(15)

        self.validate_btn = self.build_validate_button()
        bottom_buttons.addWidget(self.validate_btn)

        self.switch_btn = self.build_switch_button()
        bottom_buttons.addWidget(self.switch_btn)

        main.addLayout(bottom_buttons)

        # Enable file drag-and-drop
        self.setAcceptDrops(True)
        self.setLayout(main)

    # ------------------------------------------------------------
    # UI Builders
    # ------------------------------------------------------------

    def build_back_button(self):
        # Return a button wired to the home-screen navigation signal.
        btn = QPushButton("← Back")
        btn.setFixedWidth(100)
        btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 18px;
                padding: 8px 0px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
        btn.clicked.connect(self.go_home.emit)
        return btn

    def build_title(self):
        # Return the centered title for the upload screen.
        label = QLabel("Upload CSV")
        label.setStyleSheet("color:white;")
        label.setFont(QFont("Arial", 28, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        return label

    def build_divider(self):
        # Return a horizontal separator for the screen layout.
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color:grey;")
        return line

    def build_dragndrop(self):
        # Return the label that acts as the visual drag-and-drop target.
        self.dragndrop = QLabel("Drag & Drop")
        self.dragndrop.setAlignment(Qt.AlignCenter)
        self.dragndrop.setStyleSheet("""
            QLabel {
                border: 3px dashed #888;
                padding: 60px;
                font-size: 18px;
                color: white;
            }
        """)
        return self.dragndrop

    def build_browse_button(self):
        # Return a button that opens the CSV file picker.
        btn = QPushButton("Browse files")
        btn.setStyleSheet("""
            QPushButton {
                background-color: #d9d9db;
                padding: 25px 10px;
                color: black;
                font-size: 20px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #ececec;
            }
        """)
        btn.clicked.connect(self.open_file_dialog)
        return btn

    def build_file_panel(self):
        # Build the panel that displays the selected file path.
        layout = QVBoxLayout()

        title = QLabel("📄 File Selected")
        title.setStyleSheet("color:white; font-size:22px; font-weight:bold;")

        self.file_label = QLabel("None")
        self.file_label.setStyleSheet("""
            color:#d0d0d0;
            font-size:18px;
            padding:8px;
            background-color:#2b2b2b;
            border-radius:6px;
        """)

        widget = QWidget()
        widget.setLayout(layout)
        layout.addWidget(title)
        layout.addWidget(self.file_label)

        return widget

    def build_columns_panel(self):
        # Build the panel that displays the detected CSV column order.
        layout = QVBoxLayout()

        title = QLabel("🧩 Columns Detected")
        title.setStyleSheet("color:white; font-size:22px; font-weight:bold;")

        self.columns_label = QLabel("None")
        self.columns_label.setStyleSheet("""
            color:#d0d0d0;
            font-size:18px;
            padding:8px;
            background-color:#2b2b2b;
            border-radius:6px;
        """)

        widget = QWidget()
        widget.setLayout(layout)
        layout.addWidget(title)
        layout.addWidget(self.columns_label)

        return widget

    def build_validate_button(self):
        # Return the button that validates the selected CSV.
        btn = QPushButton("Validate")
        btn.setStyleSheet("""
            QPushButton {
                background-color: #388238;
                color: white;
                font-size: 18px;
                padding: 10px 24px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a045;
            }
        """)
        btn.clicked.connect(self.on_validate_clicked)
        return btn

    def build_switch_button(self):
        # Return the button that navigates from upload to strategy settings.
        self.btn = QPushButton("Settings")
        self.btn.setStyleSheet("""
            QPushButton {
                background-color: #555;
                color: white;
                font-size: 18px;
                padding: 10px 24px;
                border-radius: 6px;
            }
            QPushButton:hover {
                background-color: #666;
            }
        """)
        self.btn.clicked.connect(self.go_settings.emit)
        return self.btn

    # ------------------------------------------------------------
    # File loading + year dropdowns
    # ------------------------------------------------------------

    def open_file_dialog(self):
        # Open the picker, then store and inspect the chosen file path.
        path, _ = QFileDialog.getOpenFileName(
            self, "Select File", "", "CSV Files (*.csv)"
        )
        if not path:
            print("[DEBUG][GUI][upload] File picker closed without selecting a CSV")
            return

        self.file_path = path
        print(f"[DEBUG][GUI][upload] File picker selected path={self.file_path!r}")
        self.file_label.setText(path)

        self.CSV = ProcessCSV(path)
        print(f"[DEBUG][GUI][upload] CSV processor created: fatalerror={self.CSV.fatalerror}, year_range={self.CSV.min_year}-{self.CSV.max_year}")
        self.build_year_dropdowns()

    def build_year_dropdowns(self):
        # Rebuild start/end year controls using the selected CSV's available years.
        # Clear existing widgets before rebuilding
        while self.year_layout.count():
            item = self.year_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        min_year, max_year = self.CSV.year_range()
        print(f"[DEBUG][GUI][upload] Rebuilding year selectors from CSV range {min_year}-{max_year}")

        # Shared style for dark-themed dropdowns
        combo_style = """
            QComboBox {
                background-color: #2b2b2b;
                color: white;
                font-size: 16px;
                padding: 8px 12px;
                border: 1px solid #555;
                border-radius: 6px;
            }
            QComboBox:hover {
                border-color: #888;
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

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(15)

        # Start year dropdown
        start_label = QLabel("Start at:")
        start_label.setStyleSheet("color:white; font-size:18px;")

        self.start_dropdown = QComboBox()
        self.start_dropdown.setFixedWidth(120)
        self.start_dropdown.setStyleSheet(combo_style)
        self.start_dropdown.addItems([str(y) for y in range(min_year, max_year)])

        # End year dropdown
        end_label = QLabel("End at:")
        end_label.setStyleSheet("color:white; font-size:18px;")

        self.end_dropdown = QComboBox()
        self.end_dropdown.setFixedWidth(120)
        self.end_dropdown.setStyleSheet(combo_style)
        # Initially populate end dropdown with all valid future years up to max_year
        self.end_dropdown.addItems(
            [str(y) for y in range(min_year + 1, max_year + 1)]
        )
        print(f"[DEBUG][GUI][upload] Year selectors populated: start_choices={self.start_dropdown.count()}, end_choices={self.end_dropdown.count()}")

        # Update valid end years when start year changes
        self.start_dropdown.currentIndexChanged.connect(self.update_end_dropdown)

        # Green Apply Button for Years
        apply_years_btn = QPushButton("Apply Years")
        apply_years_btn.setStyleSheet("""
            QPushButton {
                background-color: #388238;
                color: white;
                font-size: 16px;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #45a045;
            }
        """)
        apply_years_btn.clicked.connect(self.on_apply_years_clicked)

        row.addWidget(start_label)
        row.addWidget(self.start_dropdown)
        row.addSpacing(10)
        row.addWidget(end_label)
        row.addWidget(self.end_dropdown)
        row.addSpacing(15)
        row.addWidget(apply_years_btn)
        row.addStretch()

        self.year_layout.addLayout(row)

    def update_end_dropdown(self):
        # Keep end-year choices later than the currently selected start year.
        if not self.CSV:
            print("[DEBUG][GUI][upload] End-year selector update skipped because no CSV is loaded")
            return
        min_year, max_year = self.CSV.year_range()
        try:
            start = int(self.start_dropdown.currentText())
        except ValueError:
            print(f"[DEBUG][GUI][upload] End-year selector update skipped; invalid start-year selection={self.start_dropdown.currentText()!r}")
            return

        current_end = self.end_dropdown.currentText()

        # Block signals to prevent infinite loops while clearing/adding items
        self.end_dropdown.blockSignals(True)
        self.end_dropdown.clear()

        valid_end_years = [str(y) for y in range(start + 1, max_year + 1)]
        self.end_dropdown.addItems(valid_end_years)

        # Restore previous selection if it's still valid, otherwise pick the first valid one
        if current_end in valid_end_years:
            self.end_dropdown.setCurrentText(current_end)
        elif valid_end_years:
            self.end_dropdown.setCurrentIndex(0)

        self.end_dropdown.blockSignals(False)
        print(f"[DEBUG][GUI][upload] End-year choices refreshed for start_year={start}: available={valid_end_years}, selected={self.end_dropdown.currentText()!r}")

    def on_apply_years_clicked(self):
        # Read both dropdowns and emit the chosen [start_year, end_year] pair.
        self.start = int(self.start_dropdown.currentText())
        self.end = int(self.end_dropdown.currentText())

        self.year_range = [self.start, self.end]
        print(f"[DEBUG][GUI][upload] Applying selected year window: start_year={self.start}, end_year={self.end}")
        self.years_applied.emit(self.year_range)

    # ------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------

    def on_validate_clicked(self):
        # Validate the selected file, then show its required columns in CSV order.
        if not self.file_path:
            print("[DEBUG][GUI][upload] CSV validation requested without a selected file")
            return

        #validate it
        print(f"[DEBUG][GUI][upload] Starting CSV validation for selected path={self.file_path!r}")
        processor = ProcessCSV(self.file_path)

        if getattr(processor, "fatalerror", True):
            print(f"[DEBUG][GUI][upload] Validation failed: fatalerror={getattr(processor, 'fatalerror', True)}, detected_columns={getattr(processor, 'columns_present', None)}")
            self.columns_label.setText("Validation failed: fatal error detected.")
            return
        else:

            # 2. Build the column header order string (e.g. "date|open|high|low|close")
            # Maps each column index (0, 1, 2, ...) to its canonical name or actual CSV header
            index_to_name = {
                processor.date_loc: "Date",
                processor.opens_loc: "Opens",
                processor.highs_loc: "Highs",
                processor.lows_loc: "Lows",
                processor.closes_loc: "Closes",
            }

            # Sort by column index so the string reflects left-to-right order in the CSV
            ordered_headers = [index_to_name[idx] for idx in sorted(index_to_name)]
            header_order_str = " | ".join(ordered_headers)
            print(f"[DEBUG][GUI][upload] Validation succeeded: ordered_columns={ordered_headers}, date_format={processor.date_format!r}, available_years={processor.min_year}-{processor.max_year}")

            # Example output / UI update
            self.columns_label.setText(header_order_str)

    # ------------------------------------------------------------
    # Drag & Drop
    # ------------------------------------------------------------

    def dragEnterEvent(self, event):
        # Accept URL drops and highlight the target while a file is over it.
        if event.mimeData().hasUrls():
            print(f"[DEBUG][GUI][upload] File drag entered CSV drop area: url_count={len(event.mimeData().urls())}")
            event.acceptProposedAction()
            self.dragndrop.setStyleSheet("""
                QLabel {
                    border: 3px dashed #888;
                    padding: 60px;
                    font-size: 18px;
                    background-color:#5e5e5d;
                    color:white;
                }
            """)

    def dragLeaveEvent(self, event):
        # Restore the default target style when a dragged file leaves.
        print("[DEBUG][GUI][upload] File drag left CSV drop area")
        self.dragndrop.setStyleSheet("""
            QLabel {
                border: 3px dashed #888;
                padding: 60px;
                font-size: 18px;
                color:white;
            }
        """)

    def dropEvent(self, event):
        # Read the dropped path, reject non-CSV files, or load the CSV and its years.
        file_path = event.mimeData().urls()[0].toLocalFile()
        print(f"[DEBUG][GUI][upload] File dropped onto CSV target: path={file_path!r}")

        # Check if it is NOT a CSV file
        if not file_path.lower().endswith('.csv'):
            print(f"[DEBUG][GUI][upload] Rejected dropped file with unsupported extension: path={file_path!r}")
            # Flash RED for error feedback
            self.dragndrop.setStyleSheet("""
                QLabel {
                    border: 3px dashed #888;
                    padding: 60px;
                    font-size: 18px;
                    background-color: darkred;
                    color: white;
                }
            """)

            QTimer.singleShot(
                1000,
                lambda: self.dragndrop.setStyleSheet("""
                    QLabel {
                        border: 3px dashed #888;
                        padding: 60px;
                        font-size: 18px;
                        color:white;
                    }
                """),
            )
            
            # Display an error message to the user
            self.file_label.setText("Error: Only .csv files are allowed!")
            return  # Stop processing here

        # Brief green highlight feedback on valid file drop
        self.dragndrop.setStyleSheet("""
            QLabel {
                border: 3px dashed #888;
                padding: 60px;
                font-size: 18px;
                background-color: green;
                color: white;
            }
        """)

        QTimer.singleShot(
            1000,
            lambda: self.dragndrop.setStyleSheet("""
                QLabel {
                    border: 3px dashed #888;
                    padding: 60px;
                    font-size: 18px;
                    color:white;
                }
            """),
        )
        
        # Gets the file path from the file dropped, and displays it  
        self.file_path = file_path
        print(f"[DEBUG][GUI][upload] Accepted dropped CSV path={self.file_path!r}; emitting file path and reading metadata")
        self.file_label.setText(file_path)
        self.file_path_got.emit(self.file_path)

        self.CSV = ProcessCSV(file_path)
        print(f"[DEBUG][GUI][upload] Dropped CSV processor created: fatalerror={self.CSV.fatalerror}, year_range={self.CSV.min_year}-{self.CSV.max_year}")
        self.build_year_dropdowns()
