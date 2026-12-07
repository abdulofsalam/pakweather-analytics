from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data'
API_URL = 'https://archive-api.open-meteo.com/v1/archive'
CITIES = {'Lahore': (31.5204, 74.3587), 'Karachi': (24.8607, 67.0011),
          'Islamabad': (33.6844, 73.0479), 'Multan': (30.1575, 71.5249),
          'Peshawar': (34.0151, 71.5249)}
START, END = '2021-01-01', '2025-12-31'
HOURLY = ['temperature_2m', 'relative_humidity_2m', 'precipitation', 'wind_speed_10m']
MEASURES = ['temperature_mean', 'temperature_max', 'temperature_min', 'humidity_mean', 'precipitation', 'wind_speed_max']
COLUMNS = ['date', 'city', *MEASURES, 'year', 'month', 'season']
SEASONS = ['Winter', 'Spring', 'Summer', 'Monsoon', 'Autumn']
