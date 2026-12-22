from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field, computed_field, field_validator, model_validator


# ---------- Shared ----------

class TimeRange(BaseModel):
    start: time
    end: time

    @model_validator(mode="after")
    def end_after_start(self):
        if self.end <= self.start:
            raise ValueError("end must be later than start")
        return self


# ---------- Request: what goes in ----------

def next_monday() -> date:
    # Lambda's clock runs on UTC, so ask for the date in California
    today = datetime.now(ZoneInfo("America/Los_Angeles")).date()
    return today + timedelta(days=7 - today.weekday())


class WorkHours(TimeRange):
    start: time = time(8, 0)
    end: time = time(18, 0)


class ScheduleRequest(BaseModel):
    metro: str = Field(min_length=1)
    gigs: list[str] = Field(min_length=1, max_length=8)
    work_hours: WorkHours = WorkHours()
    week_start: date = Field(default_factory=next_monday)

    @field_validator("week_start")
    @classmethod
    def must_be_monday(cls, value: date) -> date:
        if value.weekday() != 0:
            raise ValueError("week_start must be a Monday")
        return value


# ---------- Response: what comes out ----------

class Block(TimeRange):
    date: date
    gig: str
    expected_income: float = Field(ge=0)
    reason: str


class PayRate(BaseModel):
    gig: str
    hourly_pay: float = Field(gt=0)
    source_url: str | None = None
    more_sources: list[str] = []  # the other pages, when the pay is an average
    is_estimate: bool

    @model_validator(mode="after")
    def no_source_means_estimate(self):
        if self.source_url is None and not self.is_estimate:
            raise ValueError("pay with no source must be marked as an estimate")
        return self


class Forecast(BaseModel):
    date: date
    effect: str
    source_url: str


class ScheduleResponse(BaseModel):
    schedule: list[Block]
    pay_rates: list[PayRate]
    forecasts: list[Forecast]
    not_found: list[str]
    note: str = "Income is an estimate before fuel, fees and tax."

    @computed_field
    @property
    def total_income(self) -> float:
        return round(sum(block.expected_income for block in self.schedule), 2)
