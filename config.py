"""Central configuration for the Raspberry Pi plant moisture / humidity project.

Every script imports its paths and modelling constants from here, so the whole
pipeline can be re-pointed at a new dataset by editing a single file.
"""
from pathlib import Path

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
MODEL_DIR = PROJECT_ROOT / "models"
FIGURE_DIR = PROJECT_ROOT / "figures"
OUTPUT_DIR = PROJECT_ROOT / "outputs"

RAW_CSV = DATA_DIR / "soil_moisture_raw.csv"
PROCESSED_CSV = DATA_DIR / "soil_moisture_processed.csv"
SCALER_JSON = MODEL_DIR / "scaler_params.json"

LINEAR_MODEL = MODEL_DIR / "linear_regression.joblib"
LSTM_MODEL = MODEL_DIR / "lstm_humidity.keras"
LSTM_TFLITE = MODEL_DIR / "lstm_humidity.tflite"
METRICS_JSON = OUTPUT_DIR / "metrics.json"

for _directory in (DATA_DIR, MODEL_DIR, FIGURE_DIR, OUTPUT_DIR):
    _directory.mkdir(parents=True, exist_ok=True)

# --------------------------------------------------------------------------- #
# Sensor / logging settings (Raspberry Pi)
# --------------------------------------------------------------------------- #
DHT_PIN = 4                 # DHT22 data pin (GPIO4 / physical pin 7)
ADC_CHANNEL = 0             # MCP3008 channel used by the soil probe
ADC_CLK, ADC_MISO, ADC_MOSI, ADC_CS = 11, 9, 10, 8   # SPI pins (BCM)
SAMPLE_INTERVAL_MIN = 30    # assignment requires a sample every 30 minutes
SOIL_DRY_RAW = 520          # ADC value in dry air  -> calibrate per probe
SOIL_WET_RAW = 260          # ADC value in a glass of water -> calibrate

# FC-28 digital output (DO) fallback: no ADC / DHT22 required
SOIL_DIGITAL_PIN = 17       # FC-28 DO (GPIO17 / physical pin 11)
SOIL_DIGITAL_WET_LEVEL = 0  # this FC-28 module outputs LOW when the probe is wet

# Column names written by the logger and used by every later stage
COL_TIME = "timestamp"
COL_TEMP = "temperature_c"
COL_HUM = "humidity_pct"
COL_SOIL = "soil_moisture_pct"
VALUE_COLS = [COL_TEMP, COL_HUM, COL_SOIL]
TARGET = COL_HUM            # humidity trend is the project objective

# --------------------------------------------------------------------------- #
# Pre-processing
# --------------------------------------------------------------------------- #
RESAMPLE_RULE = "30min"     # fixed time grid
INTERP_LIMIT = 4            # fill at most 2 hours of consecutive gaps
MEDIAN_WINDOW = 3           # median filter kills single-sample spikes
MA_WINDOW = 5               # centred moving average (2.5 h) smooths noise

# --------------------------------------------------------------------------- #
# Modelling
# --------------------------------------------------------------------------- #
HORIZON_STEPS = 24          # 24 x 30 min = 12-hour forecast
WINDOW_STEPS = 48           # LSTM looks back 24 hours
TRAIN_RATIO = 0.80          # chronological split, never shuffled
RANDOM_SEED = 42

# Linear-regression feature construction
LAGS = [1, 2, 4, 12, 24, 48]
ROLL_WINDOWS = [6, 24, 48]

# Lightweight LSTM
LSTM_UNITS = 32
LSTM_DROPOUT = 0.10
LSTM_UNROLL = True          # static unroll: required for TFLite conversion
LSTM_EPOCHS = 120
LSTM_BATCH = 16
LSTM_PATIENCE = 15

RIDGE_ALPHA = 1.0           # regularisation strength of the linear baseline

