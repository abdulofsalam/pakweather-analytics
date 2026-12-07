from unittest.mock import Mock
import sqlite3
import pandas as pd
import pytest
from pydantic import ValidationError
from config import HOURLY, CITIES
from extract import extract_city
from pipeline import demo_hourly, run_pipeline
from transform import transform
from validate import validate, WeatherRecord
from load import read_database
from eda import monthly_summary, city_summary, correlation, extreme_days

START, END = '2024-02-28', '2024-03-01'


def test_api_json_extraction():
    session = Mock()
    session.get.return_value.json.return_value = {'hourly': {'time':['2024-02-28T00:00'], **{k:[1.0] for k in HOURLY}}}
    df = extract_city('Lahore', START, END, session)
    assert df.city.tolist() == ['Lahore']
    params = session.get.call_args.kwargs['params']
    assert params['models'] == 'era5' and params['timezone'] == 'Asia/Karachi'


def test_aggregation_leap_day():
    raw = demo_hourly(START, END)
    raw['temperature_2m'] = 20.0
    raw['precipitation'] = 1.0
    daily, report = transform(raw, START, END)
    assert len(daily) == 15 and report['incomplete_daily_rows'] == 0
    assert daily.precipitation.eq(24).all() and daily.temperature_mean.eq(20).all()
    assert pd.Timestamp('2024-02-29') in daily.date.values


def test_duplicate_handling():
    raw = demo_hourly(START, END)
    duplicate = raw.iloc[[0]].copy()
    conflict = raw.iloc[[1]].copy()
    conflict['temperature_2m'] += 5
    daily, report = transform(pd.concat([raw, duplicate, conflict]), START, END)
    clean, rejected = validate(daily)
    assert report['exact_hourly_duplicates_removed'] == 1
    assert report['conflicting_hourly_rows_removed'] == 2
    assert len(clean) == 14 and len(rejected) == 1


def test_missing_and_invalid_hours_rejected():
    raw = demo_hourly(START, END)
    raw.loc[0, 'relative_humidity_2m'] = 110
    raw.loc[24, 'precipitation'] = None
    daily, report = transform(raw, START, END)
    clean, rejected = validate(daily)
    assert report['invalid_hourly_values']['relative_humidity_2m'] == 1
    assert len(clean) == 13 and len(rejected) == 2


def test_pydantic_temperature_consistency():
    daily, _ = transform(demo_hourly(START, END), START, END)
    row = daily.iloc[0].to_dict()
    row['date'] = row['date'].date()
    row['temperature_mean'] = row['temperature_max'] + 1
    with pytest.raises(ValidationError):
        WeatherRecord.model_validate(row)


def test_end_to_end_database_and_eda(tmp_path):
    report = run_pipeline(START, END, demo=True, destination=tmp_path)
    df, metadata, rejected = read_database(tmp_path/'demo')
    assert report['valid_daily_rows'] == 15 and metadata['demo'] is True and rejected.empty
    assert not (tmp_path/'weather.db').exists()
    assert (tmp_path/'demo'/'weather.csv').exists()
    assert len(monthly_summary(df)) == 10 and len(city_summary(df)) == 5
    assert correlation(df).shape == (6, 6)
    assert len(extreme_days(df, -90, 0)) == 15
    run_pipeline(START, END, demo=True, destination=tmp_path)
    with sqlite3.connect(tmp_path/'demo'/'weather.db') as conn:
        assert conn.execute('SELECT COUNT(*) FROM weather').fetchone()[0] == 15
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute('INSERT INTO weather SELECT * FROM weather LIMIT 1')


def test_whole_missing_city():
    raw = demo_hourly(START, END)
    daily, report = transform(raw[raw.city != 'Karachi'], START, END)
    clean, rejected = validate(daily)
    assert report['expected_daily_rows'] == 15 and len(rejected) == 3
    assert len(clean) == 12
