from pydantic import ValidationError

from models import ScheduleRequest

basics = {"metro": "San Diego, CA", "gigs": ["rideshare", "tutoring"]}

tests = {
    "No date given": basics,
    "A Monday": {**basics, "week_start": "2027-01-04"},
    "A Wednesday": {**basics, "week_start": "2027-01-06"},
    "Empty gig list": {**basics, "gigs": []},
}

for name, data in tests.items():
    try:
        request = ScheduleRequest(**data)
        print(name, "-> ACCEPTED, week starts", request.week_start)
    except ValidationError as error:
        print(name, "-> REJECTED:", error.errors()[0]["msg"])
