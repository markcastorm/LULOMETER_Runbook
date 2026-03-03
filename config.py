"""
LULOMETER Pipeline Configuration
Central configuration module for the Lulometro data collection pipeline.
Based on CHEF_NOVARTIS architecture.
"""

from datetime import datetime

# =============================================================================
# RUN CONFIGURATION
# =============================================================================

# Timestamp for this run - used for folder naming
RUN_TIMESTAMP = datetime.now().strftime('%Y%m%d_%H%M%S')

# Debug mode - enables verbose logging
DEBUG_MODE = True

# =============================================================================
# DATA SOURCE CONFIGURATION
# =============================================================================

# Source website
BASE_URL = "https://oantagonista.com.br/"
CHART_ELEMENT_ID = "lulometro"
CHART_ELEMENT_SELECTOR = ".lulometro__canvas canvas"

# Provider information
PROVIDER_NAME = "AfricaAI"
SOURCE_NAME = "OANTOGONISTA"
SOURCE_DESCRIPTION = "O Antogonista"
DATASET_NAME = "LULOMETER"
COUNTRY = "BRA"

# =============================================================================
# BROWSER CONFIGURATION
# =============================================================================

# Set to True for headless browser (no visible window)
HEADLESS_MODE = False

# Timeouts in seconds
PAGE_LOAD_TIMEOUT = 60
ELEMENT_WAIT_TIMEOUT = 60
CHART_RENDER_DELAY = 3  # Wait for Chart.js to render

# =============================================================================
# OUTPUT COLUMN CONFIGURATION
# =============================================================================

# Column codes and descriptions - exact order as in manual data
OUTPUT_COLUMNS = [
    {
        "code": "LULOMETER.RUIMPESSIMO.B",
        "description": "Lulometer, Bad / Terrible",
        "chart_label_match": ["Ruim", "Péssimo", "Pessimo"],  # Keywords to match from chart
        "border_color": "#e33e3e"  # Red line
    },
    {
        "code": "LULOMETER.REGULAR.B",
        "description": "Lulometer, Regular",
        "chart_label_match": ["Regular"],
        "border_color": "#c0c0c0"  # Gray line
    },
    {
        "code": "LULOMETER.OTIMOBOM.B",
        "description": "Lulometer, Great / Good",
        "chart_label_match": ["Ótimo", "Otimo", "Bom"],
        "border_color": "#00a862"  # Green line
    }
]

# =============================================================================
# METADATA CONFIGURATION
# =============================================================================

# Metadata defaults for all columns
METADATA_DEFAULTS = {
    "FREQUENCY": "B",  # Business day frequency
    "MULTIPLIER": 0,
    "AGGREGATION_TYPE": "END_OF_PERIOD",
    "UNIT_TYPE": "LEVEL",
    "DATA_TYPE": "PERCENT",
    "DATA_UNIT": "PERCENT",
    "SEASONALLY_ADJUSTED": "NSA",
    "ANNUALIZED": False,
    "PROVIDER": PROVIDER_NAME,
    "SOURCE": SOURCE_NAME,
    "SOURCE_DESCRIPTION": SOURCE_DESCRIPTION,
    "COUNTRY": COUNTRY,
    "DATASET": DATASET_NAME
}

# Metadata column order - exact order as in manual META file
METADATA_COLUMNS = [
    "DESCRIPTION",
    "FREQUENCY",
    "MULTIPLIER",
    "AGGREGATION_TYPE",
    "UNIT_TYPE",
    "DATA_TYPE",
    "DATA_UNIT",
    "SEASONALLY_ADJUSTED",
    "ANNUALIZED",
    "PROVIDER",
    "SOURCE",
    "SOURCE_DESCRIPTION",
    "COUNTRY",
    "DATASET"
]

# =============================================================================
# DATE PARSING CONFIGURATION
# =============================================================================

# Month name mappings (Portuguese to number)
MONTH_MAPPINGS = {
    "Jan": 1, "Janeiro": 1,
    "Fev": 2, "Feb": 2, "Fevereiro": 2,
    "Mar": 3, "Marco": 3, "Março": 3,
    "Abr": 4, "Apr": 4, "Abril": 4,
    "Mai": 5, "May": 5, "Maio": 5,
    "Jun": 6, "Junho": 6,
    "Jul": 7, "Julho": 7,
    "Ago": 8, "Aug": 8, "Agosto": 8,
    "Set": 9, "Sep": 9, "Setembro": 9,
    "Out": 10, "Oct": 10, "Outubro": 10,
    "Nov": 11, "Novembro": 11,
    "Dez": 12, "Dec": 12, "Dezembro": 12
}

# Current year for date construction (chart labels don't include year)
CURRENT_YEAR = datetime.now().year

# =============================================================================
# FILE OUTPUT CONFIGURATION
# =============================================================================

# Base directories
BASE_DIR = "D:/Projects/SIMBA-RUNBOOKS/LULOMETER_Runbook"
OUTPUT_DIR = f"{BASE_DIR}/output"
LOGS_DIR = f"{BASE_DIR}/logs"
SCRAPER_DIR = f"{BASE_DIR}/scraper"

# Output file naming patterns
FILE_PREFIX = "LULOMETER"
DATA_FILE_PATTERN = f"{FILE_PREFIX}_DATA_{{timestamp}}.xls"
META_FILE_PATTERN = f"{FILE_PREFIX}_META_{{timestamp}}.xls"
ZIP_FILE_PATTERN = f"{FILE_PREFIX}_{{timestamp}}.zip"

# Latest folder naming
LATEST_DATA_FILE = f"{FILE_PREFIX}_DATA_latest.xls"
LATEST_META_FILE = f"{FILE_PREFIX}_META_latest.xls"
LATEST_ZIP_FILE = f"{FILE_PREFIX}_latest.zip"

# =============================================================================
# VALIDATION CONFIGURATION
# =============================================================================

# Percentage totals should approximately equal 100%
PERCENTAGE_TOLERANCE = 5  # Allow 5% deviation

# Minimum number of data points expected
MIN_DATA_POINTS = 5

# =============================================================================
# WINDOWS REGISTRY PATHS FOR CHROME VERSION DETECTION
# =============================================================================

CHROME_REGISTRY_PATHS = [
    ("HKEY_CURRENT_USER", r"Software\Google\Chrome\BLBeacon"),
    ("HKEY_LOCAL_MACHINE", r"SOFTWARE\WOW6432Node\Google\Update\Clients\{8A69D345-D564-463c-AFF1-A69D9E530F96}"),
    ("HKEY_LOCAL_MACHINE", r"SOFTWARE\Google\Chrome\BLBeacon"),
]
