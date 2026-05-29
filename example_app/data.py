from functools import lru_cache
from pathlib import Path
import json
import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@lru_cache(maxsize=None)
def load_province_metrics() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "vn_province_metrics.csv")


@lru_cache(maxsize=None)
def load_sensors() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "sensor_locations.csv")


@lru_cache(maxsize=None)
def load_sensor_daily() -> pd.DataFrame:
    df = pd.read_csv(DATA_DIR / "sensor_readings_daily.csv")
    df["date"] = pd.to_datetime(df["date"])
    return df


@lru_cache(maxsize=None)
def load_flows() -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / "province_flows.csv")


@lru_cache(maxsize=None)
def load_geojson() -> dict:
    with open(DATA_DIR / "vn_provinces_simplified.geojson", "r", encoding="utf-8") as f:
        return json.load(f)


def get_regions() -> dict:
    regions = sorted(load_province_metrics()["region"].unique().tolist())
    return {"All": "All"} | {region: region for region in regions}


def get_sensor_types() -> dict:
    types = sorted(load_sensors()["sensor_type"].unique().tolist())
    return {sensor_type: sensor_type.title() for sensor_type in types}
