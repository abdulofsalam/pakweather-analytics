"""Validate every daily row with Pydantic before database insertion."""
from datetime import date
from typing import Literal
import pandas as pd
from pydantic import BaseModel, Field, ValidationError, model_validator, ConfigDict
from config import COLUMNS
from transform import season_for


class WeatherRecord(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    date: date
    city: Literal['Lahore', 'Karachi', 'Islamabad', 'Multan', 'Peshawar']
    temperature_mean: float = Field(ge=-90, le=60)
    temperature_max: float = Field(ge=-90, le=60)
    temperature_min: float = Field(ge=-90, le=60)
    humidity_mean: float = Field(ge=0, le=100)
    precipitation: float = Field(ge=0, le=24000)
    wind_speed_max: float = Field(ge=0, le=500)
    year: int
    month: int = Field(ge=1, le=12)
    season: Literal['Winter', 'Spring', 'Summer', 'Monsoon', 'Autumn']

    @model_validator(mode='after')
    def consistency(self):
        if not self.temperature_min <= self.temperature_mean <= self.temperature_max:
            raise ValueError('Minimum <= mean <= maximum temperature required')
        if (self.year, self.month, self.season) != (self.date.year, self.date.month, season_for(self.date.month)):
            raise ValueError('Date features inconsistent')
        return self


def validate(frame):
    good, rejected, seen = [], [], set()
    for row in frame[COLUMNS].to_dict('records'):
        row['date'] = row['date'].date() if isinstance(row['date'], pd.Timestamp) else row['date']
        try:
            record = WeatherRecord.model_validate(row)
            key = (record.city, record.date)
            if key in seen:
                raise ValueError('Duplicate city/date')
            seen.add(key)
            good.append(record.model_dump(mode='json'))
        except (ValidationError, ValueError) as exc:
            rejected.append({'city': row['city'], 'date': str(row['date']), 'reason': str(exc)})
    return pd.DataFrame(good, columns=COLUMNS), pd.DataFrame(rejected, columns=['city', 'date', 'reason'])
