from pydantic import ValidationError

from models import Block, PayRate, ScheduleResponse

# Everything in this sample is made up.
sample = {
    "schedule": [
        {"date": "2027-01-04", "start": "08:00", "end": "12:00", "gig": "rideshare",
         "expected_income": 88, "reason": "Normal weekday morning demand"},
        {"date": "2027-01-04", "start": "15:00", "end": "18:00", "gig": "tutoring",
         "expected_income": 105, "reason": "Students are free after school"},
        {"date": "2027-01-05", "start": "08:00", "end": "12:00", "gig": "rideshare",
         "expected_income": 110, "reason": "Rain should raise demand for rides"},
    ],
    "pay_rates": [
        {"gig": "rideshare", "hourly_pay": 22, "source_url": "https://example.com/pay",
         "is_estimate": False},
        {"gig": "tutoring", "hourly_pay": 35, "is_estimate": True},
    ],
    "forecasts": [
        {"date": "2027-01-05", "effect": "Rain raises rideshare demand",
         "source_url": "https://example.com/weather"},
    ],
    "not_found": ["traffic"],
}

response = ScheduleResponse(**sample)
print(response.model_dump_json(indent=2))
print()

bad_tests = {
    "Block ends before it starts": (Block, {**sample["schedule"][0], "end": "07:00"}),
    "Pay with no source, not an estimate": (PayRate, {"gig": "tutoring", "hourly_pay": 35, "is_estimate": False}),
}

for name, (model, data) in bad_tests.items():
    try:
        model(**data)
        print(name, "-> PROBLEM: it was accepted")
    except ValidationError as error:
        print(name, "-> REJECTED:", error.errors()[0]["msg"])
