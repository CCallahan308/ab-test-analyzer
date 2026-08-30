"""Central config: colors, formats, constants. Shared across the app.

A single source of truth for the visual system so every chart, tile, and
callout reads as one deliberate design, not a pile of defaults.
"""

# --------------------------------------------------------------------------- #
# Experimentation thresholds
# --------------------------------------------------------------------------- #
# Minimum worthwhile effect: the pre-specified smallest ABSOLUTE lift in
# conversion rate (0.01 = 1 percentage point) that would justify shipping.
# Justification: a sub-1pp conversion change would not cover the engineering,
# QA, and ongoing maintenance cost of the new page for this product. Power is
# computed against THIS fixed target ("power_vs_mde"), never against the
# observed effect — post-hoc "observed power" is a monotone transform of the
# p-value and adds no information, so it is reported but never drives decisions.
MIN_WORTHWHILE_EFFECT = 0.01

# --------------------------------------------------------------------------- #
# Palette — a restrained "analyst" system: navy ink, one blue accent, and
# semantic green/red/amber for good/bad/caution. Keys used by legacy code
# (primary/positive/negative/neutral/muted/bg) are preserved.
# --------------------------------------------------------------------------- #
INK = "#0B1F33"  # near-black navy — titles, primary text
NAVY = "#13293D"  # deep navy — bar fills, strong marks
PRIMARY = "#2563EB"  # blue-600 — accent, trend lines
ACCENT = "#0EA5E9"  # sky-500 — secondary series
POSITIVE = "#0E9F6E"  # emerald — profit, upside
NEGATIVE = "#E02424"  # red — loss, downside
WARNING = "#C2790B"  # amber-600 — caution / discount depth
NEUTRAL = "#64748B"  # slate-500 — muted marks
MUTED = "#94A3B8"  # slate-400 — secondary labels
GRID = "#E8EDF3"  # hairline gridlines
BORDER = "#E2E8F0"  # card borders
CARD = "#FFFFFF"
BG = "#F7F9FC"  # app background wash

PALETTE = {
    "primary": PRIMARY,
    "positive": POSITIVE,
    "negative": NEGATIVE,
    "neutral": NEUTRAL,
    "muted": MUTED,
    "bg": BG,
    "ink": INK,
    "navy": NAVY,
    "warning": WARNING,
    "grid": GRID,
    "border": BORDER,
}

# Categorical colors for segments/categories — cohesive, color-blind safe-ish.
SEGMENT_COLORS = ["#2563EB", "#0E9F6E", "#C2790B", "#7C3AED", "#DB2777", "#0891B2"]

# Sequential ramp for heatmaps (light slate -> deep blue).
SEQUENTIAL = [
    [0.0, "#F1F5F9"],
    [0.5, "#93C5FD"],
    [1.0, "#1E3A8A"],
]

# Typography — one system stack, used in CSS and Plotly alike.
FONT_FAMILY = (
    "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
)

# Number formats
MONEY_FMT = "${:,.0f}"
MONEY_FMT_2 = "${:,.2f}"
PCT_FMT = "{:+.1%}"
PCT_FMT_PLAIN = "{:.1%}"
PTS_FMT = "{:+.1f} pts"

# Forecast horizon (days) for the projection section
FORECAST_HORIZON_DAYS = 90
CONFIDENCE_INTERVAL = 0.80

MONTH_ABBR = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
