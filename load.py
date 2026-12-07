"""Load validated data into a SQLite database and export a CSV snapshot."""
import json
from contextlib import closing
import sqlite3
from pathlib import Path
import tempfile
import pandas as pd
from config import DATA_DIR


def load(clean, rejected, report, destination=DATA_DIR):
    if clean.empty:
        raise ValueError('No valid rows; existing database will not be overwritten.')
    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)
    # Build a fresh snapshot first. Database is authoritative; CSVs are exports.
    with tempfile.TemporaryDirectory(dir=destination) as tmp:
        tmp = Path(tmp)
        with closing(sqlite3.connect(tmp / 'weather.db')) as conn, conn:
            clean.to_sql('weather', conn, index=False, if_exists='replace')
            conn.execute('CREATE UNIQUE INDEX weather_city_date ON weather(city, date)')
            rejected.to_sql('rejected', conn, index=False, if_exists='replace')
            conn.execute('CREATE TABLE metadata (report TEXT NOT NULL)')
            conn.execute('INSERT INTO metadata VALUES (?)', (json.dumps(report),))
        clean.to_csv(tmp / 'weather.csv', index=False)
        rejected.to_csv(tmp / 'rejected.csv', index=False)
        (tmp / 'quality_report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        for file in ['weather.csv', 'rejected.csv', 'quality_report.json', 'weather.db']:
            (tmp / file).replace(destination / file)


def read_database(destination=DATA_DIR):
    path = Path(destination) / 'weather.db'
    if not path.exists():
        raise FileNotFoundError('Run the ETL pipeline first.')
    with closing(sqlite3.connect(path)) as conn:
        df = pd.read_sql_query('SELECT * FROM weather ORDER BY date, city', conn, parse_dates=['date'])
        report = json.loads(conn.execute('SELECT report FROM metadata').fetchone()[0])
        rejected = pd.read_sql_query('SELECT * FROM rejected', conn)
    return df, report, rejected
