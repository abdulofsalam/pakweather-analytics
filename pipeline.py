"""Run the ETL pipeline. Demo mode is deliberately separate from real data."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
from config import START, END, CITIES, DATA_DIR
from extract import extract_all
from transform import transform
from validate import validate
from load import load


def demo_hourly(start, end):
    """Synthetic data for testing only, NOT measured or reanalysis weather."""
    rng = np.random.default_rng(42)
    times = pd.date_range(start, pd.Timestamp(end) + pd.Timedelta(hours=23), freq='h')
    frames = []
    for i, city in enumerate(CITIES):
        seasonal = np.sin(2*np.pi*(times.dayofyear.to_numpy()-100)/365.25)
        diurnal = np.sin(2*np.pi*(times.hour.to_numpy()-8)/24)
        frames.append(pd.DataFrame({'time': times, 'city': city,
            'temperature_2m': 24 + i*.5 + 10*seasonal + 4*diurnal + rng.normal(0, 1, len(times)),
            'relative_humidity_2m': np.clip(55 - 12*diurnal + rng.normal(0, 6, len(times)), 0, 100),
            'precipitation': rng.choice([0., 0., 0., .2, 1.], len(times)),
            'wind_speed_10m': rng.uniform(1, 25, len(times))}))
    return pd.concat(frames, ignore_index=True)


def run_pipeline(start=START, end=END, demo=False, destination=DATA_DIR, progress=print):
    start, end = pd.Timestamp(start).date().isoformat(), pd.Timestamp(end).date().isoformat()
    if start > end or end >= datetime.now(timezone.utc).date().isoformat():
        raise ValueError('Use an ordered date range entirely in the past.')
    raw = demo_hourly(start, end) if demo else extract_all(start, end, progress)
    progress('Transforming hourly records with pandas...')
    daily, report = transform(raw, start, end)
    progress('Validating daily records with Pydantic...')
    clean, rejected = validate(daily)
    report.update(source='SYNTHETIC DEMO — NOT REAL WEATHER' if demo else 'Open-Meteo / ERA5 historical reanalysis',
                  demo=demo, start=start, end=end, valid_daily_rows=len(clean), rejected_daily_rows=len(rejected),
                  coverage_pct=round(100*len(clean)/len(daily), 2),
                  generated_at=datetime.now(timezone.utc).isoformat())
    progress('Loading SQLite and CSV...')
    destination = Path(destination)
    if demo:
        destination = destination / 'demo'
    load(clean, rejected, report, destination)
    progress(f'Saved {len(clean):,} validated rows to {destination}; rejected {len(rejected):,}.')
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--start', default=START)
    parser.add_argument('--end', default=END)
    parser.add_argument('--demo', action='store_true', help='Use clearly labeled synthetic data in data/demo only')
    args = parser.parse_args()
    run_pipeline(args.start, args.end, args.demo)
