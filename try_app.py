from app import run
from models import ScheduleRequest

request = ScheduleRequest(
    metro="San Diego, CA",
    gigs=["rideshare", "tutoring", "furniture assembly"],
    work_hours={"start": "09:00", "end": "17:00"},
)
print(run(request).model_dump_json(indent=2))
