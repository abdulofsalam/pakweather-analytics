"""Clean hourly records and use pandas to build daily summaries."""
import numpy as np
import pandas as pd
from config import HOURLY, CITIES, MEASURES


def season_for(month):
    # Project-defined seasonal grouping, not a universal climate classification.
    if month in (12, 1, 2): return 'Winter'
    if month in (3, 4): return 'Spring'
    if month in (5, 6): return 'Summer'
    if month in (7, 8, 9): return 'Monsoon'
    return 'Autumn'


def transform(raw, start, end):
    df = raw.copy()
    report = {'raw_hourly_rows': len(df), 'raw_missing_by_variable': {k: int(df[k].isna().sum()) for k in HOURLY}}
    df['time'] = pd.to_datetime(df['time'], errors='coerce')
    for col in HOURLY:
        df[col] = pd.to_numeric(df[col], errors='coerce').replace([np.inf, -np.inf], np.nan)
    valid_keys = (df['time'].notna() & df['city'].isin(CITIES) &
                  df['time'].between(pd.Timestamp(start), pd.Timestamp(end) + pd.Timedelta(hours=23)) &
                  df['time'].dt.minute.eq(0) & df['time'].dt.second.eq(0) & df['time'].dt.microsecond.eq(0))
    report['invalid_hourly_keys'] = int((~valid_keys).sum())
    df = df.loc[valid_keys].copy()
    # Remove exact duplicate records. Conflicting duplicate timestamps invalidate that hour.
    before = len(df)
    df = df.drop_duplicates(subset=['city', 'time', *HOURLY])
    report['exact_hourly_duplicates_removed'] = before - len(df)
    conflicts = df.duplicated(['city', 'time'], keep=False)
    report['conflicting_hourly_rows_removed'] = int(conflicts.sum())
    df = df.loc[~conflicts].copy()
    bounds = {'temperature_2m': (-90, 60), 'relative_humidity_2m': (0, 100),
              'precipitation': (0, 1000), 'wind_speed_10m': (0, 500)}
    report['invalid_hourly_values'] = {}
    for col, (low, high) in bounds.items():
        bad = df[col].notna() & ~df[col].between(low, high)
        report['invalid_hourly_values'][col] = int(bad.sum())
        df.loc[bad, col] = np.nan
    df['date'] = df['time'].dt.normalize()
    grouped = df.groupby(['city', 'date'])
    daily = grouped.agg(temperature_mean=('temperature_2m', 'mean'),
                        temperature_max=('temperature_2m', 'max'),
                        temperature_min=('temperature_2m', 'min'),
                        humidity_mean=('relative_humidity_2m', 'mean'),
                        precipitation=('precipitation', lambda x: x.sum(min_count=24)),
                        wind_speed_max=('wind_speed_10m', 'max')).reset_index()
    counts = grouped[HOURLY].count()
    complete = counts.eq(24).all(axis=1)
    daily = daily.merge(complete.rename('complete_hours').reset_index(), on=['city', 'date'])
    # Missing days appear explicitly, so coverage is measured against the requested interval.
    expected = pd.MultiIndex.from_product([list(CITIES), pd.date_range(start, end)], names=['city', 'date']).to_frame(index=False)
    daily = expected.merge(daily, how='left', on=['city', 'date'])
    incomplete = ~daily['complete_hours'].eq(True)
    report['expected_daily_rows'] = len(expected)
    report['incomplete_daily_rows'] = int(incomplete.sum())
    # Never fill missing precipitation with zero or invent missing observations.
    daily.loc[incomplete, MEASURES] = np.nan
    daily = daily.drop(columns='complete_hours')
    daily['year'] = daily.date.dt.year
    daily['month'] = daily.date.dt.month
    daily['season'] = daily.month.map(season_for)
    return daily, report
