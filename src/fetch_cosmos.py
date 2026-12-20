"""Retrieve COSMOS-UK half-hour records and map them onto the project schema.

COSMOS-UK is a UKCEH soil-moisture and meteorology network. Its public
OGC-EDR API (https://cosmos-api.ceh.ac.uk) serves 30-minute records for more
than 50 sites without an API key. This module pulls one site and keeps three
parameters:

    ta          air temperature (degC)   -> temperature_c
    rh          relative humidity (%)    -> humidity_pct
    tdt1_vwc    soil water content (%)   -> soil_moisture_pct

The result is written to ``data/soil_moisture_raw.csv`` in the same layout the
Raspberry Pi logger produces, so ``preprocess.py`` and the models do not need
to know where the records came from.

Examples
--------
    python -m src.fetch_cosmos
    python -m src.fetch_cosmos --site WIMPL --start 2025-06-01 --end 2025-06-15
    python -m src.fetch_cosmos --zip data/cosmos_raw.zip

Data licence: Open Government Licence v3.0. Citation: Cooper et al. (2021),
Earth System Science Data 13, 1737-1757, https://doi.org/10.5194/essd-13-1737-2021
"""
from __future__ import annotations

import argparse
import io
import json
import re
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

import config as cfg

API_ROOT = "https://cosmos-api.ceh.ac.uk"
RESOLUTION = "30M"
DEFAULT_PARAMS = ("ta", "rh", "tdt1_vwc")
FIELDS = ["timestamp", "temperature_c", "humidity_pct", "soil_moisture_pct"]
META_FIELDS = {
    "ta": "temperature_c",
    "rh": "humidity_pct",
}
DATA_LINE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}")


def fetch(site: str, start: str, end: str, target: Path,
          params: tuple[str, ...] = DEFAULT_PARAMS) -> Path:
    """Request one site/window as a CSV-in-ZIP and persist it beside the dataset."""
    query = urllib.parse.urlencode(
        {
            "datetime": f"{start}T00:00:00Z/{end}T00:00:00Z",
            "parameter-name": ",".join(params),
            "f": "csv",
        }
    )
    url = f"{API_ROOT}/collections/{RESOLUTION}/locations/{site}?{query}"
    print(f"[cosmos] downloading {site} {start}..{end}")
    with urllib.request.urlopen(url, timeout=180) as response:
        blob = response.read()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(blob)
    print(f"[cosmos] {len(blob) / 1024:.1f} KiB -> {target}")
    return target


def _read_member(path: Path) -> tuple[pd.DataFrame, dict]:
    """Parse one COSMOS CSV: header metadata first, then timestamped readings."""
    lines = path.read_text(encoding="utf-8-sig", errors="replace").splitlines()
    first_data = next((i for i, line in enumerate(lines) if DATA_LINE.match(line)), None)
    if first_data is None:
        raise ValueError(f"{path.name}: no timestamped rows")

    header: dict[str, str] = {}
    for line in lines[:first_data]:
        key, _, value = line.partition(",")
        header[key.strip()] = value.strip()

    param_ids = [p.strip() for p in header["parameter-id"].split(",") if p.strip()]
    table = pd.read_csv(
        io.StringIO("\n".join(lines[first_data:])),
        names=["timestamp", *param_ids],
        header=None,
    )
    table["timestamp"] = pd.to_datetime(table["timestamp"], utc=True, errors="coerce")
    for name in param_ids:
        table[name] = pd.to_numeric(table[name], errors="coerce")
    return table, header


def _unpack(archive: Path) -> list[Path]:
    extracted: list[Path] = []
    workdir = cfg.DATA_DIR / "cosmos_unpacked"
    workdir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive) as bundle:
        for name in bundle.namelist():
            if name.lower().endswith(".csv"):
                bundle.extract(name, workdir)
                extracted.append(workdir / name)
    return extracted


def to_schema(tables: list[pd.DataFrame], soil: str) -> pd.DataFrame:
    raw = pd.concat(tables, ignore_index=True).sort_values("timestamp")
    raw = raw.drop_duplicates("timestamp", keep="last")

    frame = pd.DataFrame({"timestamp": raw["timestamp"]})
    for source, target in META_FIELDS.items():
        if source not in raw.columns:
            raise SystemExit(f"COSMOS response has no '{source}' column")
        frame[target] = raw[source]

    vwc_columns = [c for c in raw.columns if c.endswith("_vwc")]
    if soil in raw.columns:
        frame["soil_moisture_pct"] = raw[soil]
    elif vwc_columns:
        frame["soil_moisture_pct"] = raw[vwc_columns[0]]
        print(f"[cosmos] {soil} unavailable, using {vwc_columns[0]}")
    else:
        frame["soil_moisture_pct"] = np.nan

    frame["humidity_pct"] = frame["humidity_pct"].clip(0, 100)
    frame["soil_moisture_pct"] = frame["soil_moisture_pct"].clip(0, 100)
    frame["temperature_c"] = frame["temperature_c"].where(
        frame["temperature_c"].between(-40, 60)
    )

    frame = frame.set_index("timestamp").sort_index()
    frame = frame.resample(cfg.RESAMPLE_RULE).mean()
    for column in FIELDS[1:]:
        frame[column] = frame[column].interpolate(
            method="time", limit=cfg.INTERP_LIMIT, limit_direction="both"
        )
    frame = frame.reset_index()
    return frame[FIELDS]


def run(site: str, start: str, end: str, archive: Path | None = None,
        soil: str = "tdt1_vwc") -> pd.DataFrame:
    if archive is None:
        stamp = f"{start.replace('-', '')}_{end.replace('-', '')}"
        archive = cfg.DATA_DIR / f"cosmos_{site}_{stamp}.zip"
        fetch(site, start, end, archive)

    tables = []
    for csv_path in _unpack(archive):
        table, header = _read_member(csv_path)
        tables.append(table)
        print(f"[cosmos] {csv_path.name}: {len(table)} rows, site {header.get('site-id')}")
    if not tables:
        raise SystemExit("No CSV inside the COSMOS archive")

    frame = to_schema(tables, soil)
    cfg.RAW_CSV.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(cfg.RAW_CSV, index=False, float_format="%.3f")

    provenance = {
        "source": "COSMOS-UK 30-minute API",
        "site": site,
        "period_utc": [str(frame["timestamp"].min()), str(frame["timestamp"].max())],
        "rows": int(len(frame)),
        "soil_parameter": soil,
        "licence": "Open Government Licence v3.0",
        "citation": "Cooper et al. (2021), Earth Syst. Sci. Data 13, 1737-1757, "
                    "https://doi.org/10.5194/essd-13-1737-2021",
        "retrieved_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (cfg.DATA_DIR / "cosmos_provenance.json").write_text(
        json.dumps(provenance, indent=2), encoding="utf-8"
    )

    print(f"[cosmos] {len(frame)} rows -> {cfg.RAW_CSV}")
    print(frame.describe().round(2).to_string())
    return frame


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--site", default="ALIC1")
    parser.add_argument("--start", default="2025-05-01")
    parser.add_argument("--end", default="2025-07-01")
    parser.add_argument("--soil", default="tdt1_vwc")
    parser.add_argument("--zip", type=Path, default=None,
                        help="reuse a downloaded COSMOS ZIP instead of downloading")
    args = parser.parse_args()
    run(args.site, args.start, args.end, args.zip, args.soil)


if __name__ == "__main__":
    main()
