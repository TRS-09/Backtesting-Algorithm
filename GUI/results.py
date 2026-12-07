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
    save_results = Signal()

    def __init__(self):
        super().__init__()

        # Assemble the results screen from its graph, text, and navigation widgets.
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
        # Return the centered page title.
        label = QLabel("Results")
        label.setStyleSheet("color: white;")
        label.setFont(QFont("Arial", 28, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        return label

    def build_divider(self):
        # Return a horizontal separator for the page layout.
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: grey;")
        return line

    def build_graph_panel(self):
        # Create the Matplotlib figure, axes, and Qt canvas used by update_graph.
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
        # Create the read-only text area for result details.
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
        # Return the styled Save Results button.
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
        btn.clicked.connect(self.save_results.emit)
        return btn



    # ------------------------------------------------------------
    # Graph Plotting Helper
    # ------------------------------------------------------------
    def _clean_y_values(self, y_vals):
        # y_vals comes from one plotted series; None marks dates before that strategy starts.
        # Swap None padding with NaN so matplotlib skips unstarted days cleanly
        if not y_vals:
            return []
        return [float("nan") if v is None else float(v) for v in y_vals]

    def _find_starting_cash(self, series_list):
        # Search the strategy series for its first plotted balance to seed the fallback.
        # Grab the first valid numerical balance across the strategy series
        for series in series_list:
            for val in series.get("y") or []:
                if val is not None:
                    return float(val)
        return None

    def _plot_savings_benchmark(self, ref_x, x_to_idx, starting_cash, rate=0.05):
        # ref_x and x_to_idx come from update_graph; starting_cash comes from a strategy y list.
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


    def update_graph(self, results_data, title="Portfolio Performance", include_savings=True):
        #results data contains [plotting_data, text analysis]

        # series_list comes from BacktestRun.results_ready: one dict per strategy and one for savings.
        # Each dict contains matching x/y lists, plus an optional label, color, and tick_indices.
        series_list = results_data[0]
        self.text_analysis = results_data[1] # {algorithm_name: [profit,return_pct,max_drawdown,num_trades,win_rate]...}

        print(f"[DEBUG][GUI][results] Updating graph: title={title!r}, series_count={len(series_list or [])}, analysis_keys={list(self.text_analysis or {})}, include_savings={include_savings}")
        for series in series_list or []:
            print(f"[DEBUG][GUI][results] Incoming series: algorithm={series.get('algorithm')!r}, label={series.get('label')!r}, x_points={len(series.get('x') or [])}, y_points={len(series.get('y') or [])}, tick_count={len(series.get('tick_indices') or [])}")

        self._update_text_analysis(self.text_analysis) #update the text portion of the screen

        self.ax.clear()

        if not series_list:
            print("[DEBUG][GUI][results] No plotting series supplied; cleared graph and returned")
            self.canvas.draw()
            return

        # Strategy x values are calendar-date strings; the longest list is the full date axis.
        ref_series = max(series_list, key=lambda s: len(s.get("x") or []))
        ref_x = ref_series.get("x") or []
        print(f"[DEBUG][GUI][results] Shared graph axis selected: reference_algorithm={ref_series.get('algorithm')!r}, reference_dates={len(ref_x)}, first_date={ref_x[0] if ref_x else None!r}, last_date={ref_x[-1] if ref_x else None!r}")
        # Convert a date string to its position on the graph's shared x axis.
        x_to_idx = {dt: idx for idx, dt in enumerate(ref_x)}

        # Used to decide whether to show a legend and whether savings needs a fallback line.
        has_any_label = False
        plotted_savings = False

        for series in series_list:
            # raw_x and y are paired values from this strategy/savings dict.
            raw_x = series.get("x") or []
            # Replace None padding with NaN so Matplotlib leaves those gaps empty.
            clean_y = self._clean_y_values(series.get("y"))
            label = series.get("label", "")
            color = series.get("color", None)
            is_savings_series = "Savings Account" in label

            # The checkbox can hide a supplied savings series.
            if is_savings_series and not include_savings:
                print(f"[DEBUG][GUI][results] Skipping savings series because include_savings is false: label={label!r}")
                continue
            if label:
                has_any_label = True

            # Convert each x value to a shared-axis index, keeping its y value paired with it.
            # Strategies supply dates; the prepared savings series supplies integer indices.
            mapped_x = []
            mapped_y = []
            for x_value, y_value in zip(raw_x, clean_y):
                if is_savings_series and isinstance(x_value, int):
                    if 0 <= x_value < len(ref_x):
                        mapped_x.append(x_value)
                        mapped_y.append(y_value)
                elif x_value in x_to_idx:
                    mapped_x.append(x_to_idx[x_value])
                    mapped_y.append(y_value)

            if mapped_x and mapped_y:
                # Plot the aligned points; the dashed style identifies the savings benchmark.
                self.ax.plot(
                    mapped_x,
                    mapped_y,
                    label=label,
                    color=color,
                    linewidth=2,
                    linestyle="--" if is_savings_series else "-",
                )
                if is_savings_series:
                    plotted_savings = True
                print(f"[DEBUG][GUI][results] Plotted series {series.get('algorithm') or label!r}: mapped_points={len(mapped_x)}, savings={is_savings_series}")
            else:
                print(f"[DEBUG][GUI][results] No points mapped for series {series.get('algorithm') or label!r}: raw_x={len(raw_x)}, cleaned_y={len(clean_y)}")

        # Older callers may omit a prepared savings dict; build a fallback in that case.
        if include_savings and not plotted_savings:
            starting_cash = self._find_starting_cash(series_list)
            print(f"[DEBUG][GUI][results] Prepared fallback savings benchmark: starting_cash={starting_cash}, reference_dates={len(ref_x)}")
            self._plot_savings_benchmark(ref_x, x_to_idx, starting_cash, rate=0.05)
            has_any_label = True

        self.ax.set_title(title, color='white', fontsize=12, pad=10)
        self.ax.set_xlabel("YEAR", color='#d0d0d0', fontsize=10)
        self.ax.set_ylabel("PORTFOLIO (£)", color='#d0d0d0', fontsize=10)

        # tick_indices comes from PlotData and marks where each calendar year starts.
        tick_indices = next(
            (s.get("tick_indices") for s in series_list if s.get("tick_indices")),
            None,
        )
        if tick_indices and ref_x:
            # Show year labels at those positions instead of every date.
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
        print(f"[DEBUG][GUI][results] Graph refresh complete: plotted_savings={plotted_savings}, legend_visible={has_any_label}")

    def _format_metric(self, val, suffix="", decimals=2, signed=False):
        if val is None:
            return "N/A"
        try:
            num = float(val)
        except (TypeError, ValueError):
            return str(val)
        if num != num:  # NaN check
            return "N/A"
        fmt = f"{num:+,.{decimals}f}" if signed else f"{num:,.{decimals}f}"
        return f"{fmt}{suffix}"

    def _update_text_analysis(self, text_analysis):
        if not text_analysis:
            print("[DEBUG][GUI][results] No text-analysis metrics supplied; showing empty-state message")
            self.text_box.setPlainText("No strategy analysis available.")
            return

        print(f"[DEBUG][GUI][results] Formatting metrics for strategies: {list(text_analysis)}")

        sections = []
        for algo_name, stats in text_analysis.items():  #[profit,return_pct,max_drawdown,num_trades,win_rate]
            stats[0] = round(stats[0],2)
            profit = stats[0]
            return_pct = stats[1]
            max_drawdown = stats[2]
            num_trades = stats[3]
            win_rate = stats[4]

            profit_str = self._format_metric(profit, decimals=2, signed=False)
            profit_display = (f"-£{abs(stats[0])}" if stats[0] < 0 else f"+£{stats[0]}") if profit_str != "N/A" else "N/A"
            return_str = self._format_metric(return_pct, suffix="%", decimals=2, signed=True)
            dd_str = self._format_metric(max_drawdown, suffix="%", decimals=2, signed=False)
            win_str = self._format_metric(win_rate, suffix="%", decimals=1, signed=False)
            trades_str = "N/A" if num_trades is None else str(num_trades)

            block = "\n".join([
                f"=== {algo_name} ===",
                f"Net Profit: {profit_display} ({return_str})",
                f"Max Drawdown: -{dd_str}" if dd_str != "N/A" and not dd_str.startswith("-") else f"Max Drawdown: {dd_str}",
                f"Trades: {trades_str} | Win Rate: {win_str}",
            ])
            sections.append(block)

        self.text_box.setPlainText("\n\n".join(sections))
        print(f"[DEBUG][GUI][results] Text analysis updated: section_count={len(sections)}")
