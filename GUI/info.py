from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QPushButton, 
    QHBoxLayout, QFrame, QScrollArea
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont


class InfoScreen(QWidget):
    # Navigation signal to return to the previous screen on the stack
    go_home = Signal()

    def __init__(self):
        super().__init__()

        # Build the scrollable indicator guide and its navigation header.
        # Main layout setup matching Results style
        main = QVBoxLayout()
        main.setSpacing(25)
        main.setContentsMargins(40, 30, 40, 40)

        # Top bar with back button and centered title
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

        # Scrollable area for content cards
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                background-color: #2b2b2b;
                border: none;
            }
            QScrollBar:vertical {
                background: #2b2b2b;
                width: 10px;
                margin: 0px;
            }
            QScrollBar::handle:vertical {
                background: #555;
                border-radius: 5px;
            }
        """)

        scroll_content = QWidget()
        scroll_content.setStyleSheet("background-color: #2b2b2b;")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(20)
        scroll_layout.setContentsMargins(0, 0, 10, 0)

        # Add Fully Explained Indicator Cards
        scroll_layout.addWidget(self.build_indicator_card(
            title="1. Exponential Moving Average (EMA)",
            description=(
                "Imagine you are tracking how fast a car is moving, but instead of looking at the speedometer "
                "right now, you calculate its average speed over the last hour. If it spent 55 minutes stuck in a traffic "
                "jam and 5 minutes speeding on the motorway, that one-hour average makes it look like it is crawling, "
                "even though it is flying right now.\n\n"
                "A standard Simple Moving Average (SMA) does that to stock prices. It treats a price from 30 days ago "
                "with the exact same importance as today's price. That causes a massive delay.\n\n"
                "The Exponential Moving Average (EMA) fixes this by changing the math so that recent days get a huge "
                "amount of weight, while older history fades away like an echo. If a stock was flat all month and suddenly "
                "explodes upward today, a normal average barely budges, but the EMA shoots straight up to catch the change "
                "immediately. It cuts through old news to tell you what the trend is doing right this second."
            ),
            pros="• Reacts much faster to recent price changes than standard averages.\n• Cuts through old historical baggage to show true current momentum.",
            cons="• Because it reacts so quickly, it can occasionally trick you into thinking a trend has changed when it was just a temporary blip."
        ))

        scroll_layout.addWidget(self.build_indicator_card(
            title="2. Relative Strength Index (RSI)",
            description=(
                "Imagine running up a steep hill as fast as you can. At first, you are full of energy and flying up. "
                "But the harder and faster you sprint, the more exhausted you get—until your muscles burn, you run out of breath, "
                "and you physically have to slow down or walk back down.\n\n"
                "The Relative Strength Index (RSI) is essentially a tiredness meter for a stock. It looks at how many days in "
                "a row the price has shot up versus how many days it has dropped, and outputs a score from 0 to 100.\n\n"
                "• Over 70 (Overbought): The stock has sprinted way too fast without a breather. Buyers are running out of money and energy, meaning a exhaustion drop is likely coming soon.\n"
                "• Below 30 (Oversold): Sellers have bashed the price down so frantically that they are running out of steam. Everyone who wanted to sell has already done so, meaning a bargain bounce is often around the corner."
            ),
            pros="• Gives you a concrete, standardized score (0 to 100) to measure market fatigue.\n• Exceptional at spotting when a price move has been stretched too far.",
            cons="• In a massively powerful market trend, a stock can stay exhausted (overbought or oversold) for weeks, which can trick you into acting too early."
        ))

        scroll_layout.addWidget(self.build_indicator_card(
            title="3. Average True Range (ATR)",
            description=(
                "Imagine walking your dog on a leash. Your dog doesn't walk in a straight line; it zig-zags back and forth, "
                "snips at grass, and jumps around while you walk steadily down the sidewalk. \n\n"
                "The Average True Range (ATR) does not care whether you are walking uphill or downhill. It does not try "
                "to tell you if the stock price is going up or down. Instead, it measures how wide your dog's zig-zags are—how much "
                "chaotic movement is happening around the main path.\n\n"
                "It calculates how many dollars or points a stock typically swings on a normal, average day (including overnight gaps). "
                "This is vital for risk management. If you know a stock normally swings by 3 dollars a day, you won't panic if it dips 2 dollars. "
                "But if market turbulence explodes and it starts swinging 15 dollars a day, the ATR spikes, warning you that the market has "
                "become dangerously wild and you need to give your trades more breathing room."
            ),
            pros="• Tells you exactly how much daily turbulence and risk a stock has.\n• Essential for knowing how far away to set safety stop-loss limits.",
            cons="• It only measures volatility and risk, meaning it gives zero hints about whether the stock is going up or down."
        ))

        scroll_area.setWidget(scroll_content)
        main.addWidget(scroll_area, stretch=1)

        self.setLayout(main)

    # ------------------------------------------------------------
    # UI Builders (Matching your Results screen style)
    # ------------------------------------------------------------

    def build_back_button(self):
        # Return a back button wired to the home-screen navigation signal.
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
        # Return the centered title for the indicator guide.
        label = QLabel("Indicator Guide & Documentation")
        label.setStyleSheet("color: white;")
        label.setFont(QFont("Arial", 24, QFont.Bold))
        label.setAlignment(Qt.AlignCenter)
        return label

    def build_divider(self):
        # Return the horizontal separator used by the guide layout.
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet("color: grey;")
        return line

    def build_indicator_card(self, title, description, pros, cons):
        # Turn the supplied indicator text into one formatted information card.
        card = QFrame()
        card.setStyleSheet("""
            QFrame {
                background-color: #323232;
                border: 1px solid #555;
                border-radius: 8px;
                padding: 15px;
            }
        """)
        
        layout = QVBoxLayout(card)
        layout.setSpacing(10)

        # Title
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #4da6ff; font-size: 18px; font-weight: bold; border: none;")
        layout.addWidget(lbl_title)

        # Description Header & Text
        lbl_desc_title = QLabel("What it is:")
        lbl_desc_title.setStyleSheet("color: white; font-size: 14px; font-weight: bold; border: none;")
        layout.addWidget(lbl_desc_title)

        lbl_desc = QLabel(description)
        lbl_desc.setWordWrap(True)
        lbl_desc.setStyleSheet("color: #d0d0d0; font-size: 14px; border: none;")
        layout.addWidget(lbl_desc)

        # Pros
        lbl_pros = QLabel(f"<b>Pros:</b><br>{pros.replace(chr(10), '<br>')}")
        lbl_pros.setWordWrap(True)
        lbl_pros.setStyleSheet("color: #5cd65c; font-size: 14px; border: none;")
        layout.addWidget(lbl_pros)

        # Cons
        lbl_cons = QLabel(f"<b>Cons:</b><br>{cons.replace(chr(10), '<br>')}")
        lbl_cons.setWordWrap(True)
        lbl_cons.setStyleSheet("color: #ff6666; font-size: 14px; border: none;")
        layout.addWidget(lbl_cons)

        return card