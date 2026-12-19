# Plant Moisture and Humidity Forecasting (ProjectSem3_2025)

This repository builds a Raspberry Pi plant-monitoring system and the full
machine-learning workflow around it. The pipeline ingests 30-minute sensor
records, removes noise and rescales the channels, runs descriptive statistics,
trains a direct multi-output regression baseline together with a compact LSTM,
and scores both against a simple persistence forecast.

The models are trained on the public **COSMOS-UK** 30-minute record from the
Alice Holt site (ALIC1), covering 1 May to 1 July 2025 (2,929 samples). The Pi
logger in `src/sensor_logger.py` writes the same CSV columns, so local readings
can be swapped in for the public dataset without any change to the modelling
code.

## Layout

```
config.py                 paths, sensor pins, model constants
run_all.py                one-command pipeline
src/
  sensor_logger.py        DHT22 + MCP3008 logger, or FC-28 DO fallback (runs on the Pi)
  fetch_cosmos.py         COSMOS-UK API download and schema conversion
  simulate_data.py        7-day synthetic dataset for offline tests
  preprocess.py           cleaning, 30-min grid, denoise, min-max scaling
  eda.py                  statistics and trend figures
  features.py             lags, rolling statistics, sliding windows
  model_linear.py         multi-output Ridge, 24-step (12-hour) forecast
  model_lstm.py           LSTM (48 x 3 -> 24), Keras + TFLite export
  evaluate.py             metrics, per-horizon error, comparison figures
  predict_realtime.py     on-device 12-hour forecast from the latest window
  utils.py                plotting and metric helpers
tools/make_burndown.py    Sprint workbook (backlog, stories, burndown chart)
tools/make_diagrams.py    wiring diagram and standalone burndown figure
tools/make_data_flow.py   system data-flow figure (report slide style)
data/                     raw, processed and provenance files
figures/                  15 report-ready figures (+ hardware photos)
models/                   trained model artefacts
outputs/                  metrics, predictions, Excel workbook
presentation/             video deck, speaker script and build script
```

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python -m src.fetch_cosmos          # download COSMOS-UK (no API key needed)
python -m src.preprocess
python -m src.eda
python -m src.model_linear
python -m src.model_lstm --export-tflite
python -m src.evaluate
python -m src.predict_realtime
python tools/make_burndown.py
python tools/make_diagrams.py       # figures 13 (wiring) and 14 (burndown)
python tools/make_data_flow.py      # figure 15 (data flow)
```

`python run_all.py --real` runs the same sequence without generating the
synthetic dataset. `python -m src.sensor_logger --simulate --loop` exercises
the logger path on a machine without GPIO hardware.

## Presentation

```bash
python presentation/build_slides.py
```

This writes `presentation/ProjectSem3_2025_presentation_final_v2.pptx` (15 slides, 16:9).
The spoken script is in `presentation/speaker_script.md` and is also embedded
in the speaker notes of every slide.

## Data

| Column | Source parameter | Unit |
|---|---|---|
| `temperature_c` | `ta` | degC |
| `humidity_pct` | `rh` | % |
| `soil_moisture_pct` | `tdt1_vwc` (10 cm) | % |

COSMOS-UK is operated by the UK Centre for Ecology and Hydrology and is
licensed under the Open Government Licence v3.0. Data are cited as:

> Cooper, H. M., et al. (2021). COSMOS-UK: national soil moisture and
> hydrometeorology data for environmental science research. Earth System
> Science Data, 13, 1737-1757. https://doi.org/10.5194/essd-13-1737-2021

## Results (held-out last 20% of the timeline)

| Model | MAE | RMSE | R2 |
|---|---|---|---|
| Ridge regression | 7.664 | 10.468 | 0.675 |
| LSTM | 10.496 | 13.237 | 0.481 |
| Persistence | 17.668 | 22.753 | -0.533 |

Both learned models improve on the persistence reference. The regression model
does better here because a 12-hour-ahead humidity level is largely set by the
current reading and the daily cycle, and the lag features capture that cycle
directly. Figures 09-12 in `figures/` present the side-by-side comparison and
how error grows with the forecast horizon.

## Hardware

Two wiring options are supported:

- **Full logger** (`python -m src.sensor_logger`): DHT22 on GPIO4 plus a
  capacitive/FC-28 probe on MCP3008 channel 0 (SPI pins in `config.py`).
- **FC-28 digital fallback** (`python -m src.sensor_logger --digital-soil`):
  FC-28 VCC -> 3.3 V, GND -> GND, DO -> GPIO17; no ADC or DHT22 is needed.
  The logger records wet/dry as 100/0 percent and leaves temperature and
  humidity empty. `figures/13_wiring_diagram.png` shows this setup.

`--simulate` writes a realistic synthetic stream for machines without GPIO
hardware.

### Hardware evidence

The `figures/hardware/` folder holds the test photographs:

| Image | What it shows |
|---|---|
| `01_raspberry_pi_setup.jpg` | Raspberry Pi 5 with the FC-28 comparator board connected |
| `02_probe_in_potted_plant.jpg` | FC-28 probe inserted in the potted plant |
| `03_wiring_closeup.jpg` | Close-up of the VCC/GND/DO wiring to the GPIO header |
| `04_terminal_dry_wet.jpg` | `--digital-soil` output showing 0.0 (dry) and 100.0 (wet) |
| `05_dry_state.jpg` | Dry state photo: terminal line `soil_moisture_pct: 0.0` |
| `06_wet_state.jpg` | Wet state photo: terminal line `soil_moisture_pct: 100.0` |

## Note on the report

This repository holds the code, data, figures, metrics and Sprint workbook.
The written report and the demo video are delivered separately and are not
stored here.
