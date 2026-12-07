"""Export the real validated SQLite snapshot for the static Vercel dashboard."""
from pathlib import Path
from contextlib import closing
import json
import shutil
import sqlite3
import plotly

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'data' / 'weather.db'
WEB = ROOT / 'web'


def export():
    if not DB.is_file():
        raise SystemExit('Missing data/weather.db. Run python pipeline.py (without --demo).')
    with closing(sqlite3.connect(DB)) as conn:
        conn.row_factory = sqlite3.Row
        report = json.loads(conn.execute('SELECT report FROM metadata').fetchone()[0])
        rows = [dict(r) for r in conn.execute('SELECT * FROM weather ORDER BY date, city')]
        rejected = [dict(r) for r in conn.execute('SELECT * FROM rejected')]
    if report.get('demo') is not False or 'ERA5' not in report.get('source', ''):
        raise SystemExit('Only the real Open-Meteo / ERA5 snapshot can be published.')
    if not rows or len(rows) != report['valid_daily_rows']:
        raise SystemExit('Database and quality report disagree. Rebuild the real dataset.')
    WEB.mkdir(exist_ok=True)
    out = WEB / 'weather.json'
    out.write_text(json.dumps(dict(report=report, rows=rows, rejected=rejected), allow_nan=False, separators=(',', ':')), encoding='utf-8')
    shutil.copyfile(Path(plotly.__file__).parent / 'package_data' / 'plotly.min.js', WEB / 'plotly.min.js')
    print(f'Exported {len(rows):,} real records to {out}.')
    print('Local preview: python -m http.server 8000 --directory web')

if __name__ == '__main__':
    export()
