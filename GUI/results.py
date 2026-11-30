from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton,
    QHBoxLayout, QFrame, QTextEdit
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

# Matplotlib integration imports
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


class Results(QWidget):
    # Navigation signals
    go_home = Signal()

    def __init__(self):
        super().__init__()

        # Main layout setup
        main = QVBoxLayout()
        main.setSpacing(25)
        main.setContentsMargins(40, 30, 40, 40)

        # Top bar with back button, centered title, and spacer for layout symmetry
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

        # Content split: Graph area on left, Text summary on right
        content_layout = QHBoxLayout()
        content_layout.setSpacing(20)

        self.graph_container = self.build_graph_panel()
        self.text_container = self.build_text_panel()

        content_layout.addWidget(self.graph_container, stretch=3)
        content_layout.addWidget(self.text_container, stretch=2)

        main.addLayout(content_layout, stretch=1)

        # Bottom section with save option
        main.addWidget(self.build_divider())

        bottom_buttons = QHBoxLayout()
        bottom_buttons.setAlignment(Qt.AlignLeft)
        bottom_buttons.setSpacing(15)

        self.save_btn = self.build_save_button()
        bottom_buttons.addWidget(self.save_btn)

        main.addLayout(bottom_buttons)

        self.setLayout(main)

    # ------------------------------------------------------------
    # UI Builders
    # ------------------------------------------------------------

    def build_back_button(self):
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
        label = QLabel("Results")
        label.setStyleSheet("color: white;")
        label.setFont(QFont("Arial", 28, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        return label

    def build_divider(self):
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: grey;")
        return line

    def build_graph_panel(self):
        layout = QVBoxLayout()

        header = QLabel("📈 Matplotlib Graph")
        header.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")

        # Create Matplotlib Figure & Subplot styled for dark theme
        self.fig = Figure(facecolor='#2b2b2b')
        self.ax = self.fig.add_subplot(111)
        self.ax.set_facecolor('#2b2b2b')

        # Style axis lines, ticks, and labels for dark mode visibility
        self.ax.tick_params(colors='#d0d0d0', labelsize=10)
        for spine in self.ax.spines.values():
            spine.set_edgecolor('#555')

        # Create the Canvas widget
        self.canvas = FigureCanvas(self.fig)
        self.canvas.setStyleSheet("""
            QWidget {
                background-color: #2b2b2b;
                border: 1px solid #555;
                border-radius: 6px;
            }
        """)

        widget = QWidget()
        widget.setLayout(layout)
        layout.addWidget(header)
        layout.addWidget(self.canvas, stretch=1)

        return widget

    def build_text_panel(self):
        layout = QVBoxLayout()

        header = QLabel("📋 Output Details")
        header.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")

        # Styled text box for summary output / log text
        self.text_box = QTextEdit()
        self.text_box.setReadOnly(True)
        self.text_box.setPlaceholderText("Results output text will appear here...")
        self.text_box.setStyleSheet("""
            QTextEdit {
                background-color: #2b2b2b;
                color: #d0d0d0;
                font-size: 16px;
                padding: 12px;
                border: 1px solid #555;
                border-radius: 6px;
            }
        """)

        widget = QWidget()
        widget.setLayout(layout)
        layout.addWidget(header)
        layout.addWidget(self.text_box, stretch=1)

        return widget

    def build_save_button(self):
        btn = QPushButton("Save Results")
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
        return btn

    # ------------------------------------------------------------
    # Graph Plotting Helper
    # ------------------------------------------------------------
    def _clean_y_values(self, y_vals):
        # Swap None padding with NaN so matplotlib skips unstarted days cleanly
        if not y_vals:
            return []
        return [float("nan") if v is None else float(v) for v in y_vals]

    def _find_starting_cash(self, series_list):
        # Grab the first valid numerical balance across the strategy series
        for series in series_list:
            for val in series.get("y") or []:
                if val is not None:
                    return float(val)
        return None

    def _plot_savings_benchmark(self, ref_x, x_to_idx, starting_cash, rate=0.05):
        # Plot a compound savings benchmark across the visible calendar range
        if not ref_x or starting_cash is None:
            return

        start_year = int(str(ref_x[0])[:4])
        end_year = int(str(ref_x[-1])[:4])

        # Find the earliest index on the reference x-axis where a year starts
        year_start_indices = {}
        for idx, dt_str in enumerate(ref_x):
            yr_str = str(dt_str)[:4]
            if yr_str.isdigit():
                yr = int(yr_str)
                if yr not in year_start_indices:
                    year_start_indices[yr] = idx

        x_idx = [0]
        y_vals = [starting_cash]
        current_cash = starting_cash

        for yr in range(start_year + 1, end_year + 2):
            current_cash = current_cash * (1.0 + rate)
            milestone_date = f"{yr}-01-01"
            if milestone_date in x_to_idx:
                idx = x_to_idx[milestone_date]
                if idx not in x_idx:
                    x_idx.append(idx)
                    y_vals.append(current_cash)
            elif yr in year_start_indices:
                idx = year_start_indices[yr]
                if idx not in x_idx:
                    x_idx.append(idx)
                    y_vals.append(current_cash)

        last_idx = len(ref_x) - 1
        if last_idx not in x_idx:
            x_idx.append(last_idx)
            y_vals.append(current_cash)

        self.ax.plot(
            x_idx,
            y_vals,
            label=f"Savings Account ({int(rate * 100)}% AER)",
            color="#9e9e9e",
            linewidth=2,
            linestyle="--",
        )

    def update_graph(self, series_list, title="Portfolio Performance", include_savings=True):
        self.ax.clear()

        if not series_list:
            self.canvas.draw()
            return

        # Use the longest x series (full calendar dates) as the reference axis
        ref_series = max(series_list, key=lambda s: len(s.get("x") or []))
        ref_x = ref_series.get("x") or []
        x_to_idx = {dt: idx for idx, dt in enumerate(ref_x)}

        has_any_label = False

        for series in series_list:
            raw_x = series.get("x") or []
            clean_y = self._clean_y_values(series.get("y"))
            label = series.get("label", "")
            color = series.get("color", None)

            # Skip a pre-built savings dict if we draw the benchmark directly here
            if "Savings Account" in label and include_savings:
                continue

            if label:
                has_any_label = True

            # Map date strings onto reference calendar indices so every curve lines up
            mapped_x = [x_to_idx[dt] for dt in raw_x if dt in x_to_idx]
            mapped_y = [
                clean_y[i] for i, dt in enumerate(raw_x)
                if dt in x_to_idx and i < len(clean_y)
            ]

            if mapped_x and mapped_y:
                self.ax.plot(mapped_x, mapped_y, label=label, color=color, linewidth=2)

        if include_savings:
            starting_cash = self._find_starting_cash(series_list)
            self._plot_savings_benchmark(ref_x, x_to_idx, starting_cash, rate=0.05)
            has_any_label = True

        self.ax.set_title(title, color='white', fontsize=12, pad=10)
        self.ax.set_xlabel("YEAR", color='#d0d0d0', fontsize=10)
        self.ax.set_ylabel("PORTFOLIO (£)", color='#d0d0d0', fontsize=10)

        # Apply year ticks once from the first series that provides them
        tick_indices = next(
            (s.get("tick_indices") for s in series_list if s.get("tick_indices")),
            None,
        )
        if tick_indices and ref_x:
            valid_ticks = [i for i in tick_indices if 0 <= i < len(ref_x)]
            self.ax.set_xticks(valid_ticks)
            self.ax.set_xticklabels([str(ref_x[i])[:4] for i in valid_ticks])

        # Re-apply dark theme styling after clearing axes
        self.ax.set_facecolor('#2b2b2b')
        self.ax.tick_params(colors='#d0d0d0', labelsize=10)
        for spine in self.ax.spines.values():
            spine.set_edgecolor('#555')

        if has_any_label:
            self.ax.legend(
                facecolor='#323232',
                edgecolor='#555',
                labelcolor='white',
                fontsize=9,
            )

        self.fig.tight_layout()
        self.canvas.draw()