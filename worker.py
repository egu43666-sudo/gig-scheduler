"""The slow Lambda. It runs the three agents and saves the schedule."""
from app import log, run
from jobs import finish_job
from models import ScheduleRequest


def handler(event, context):
    try:
        response = run(ScheduleRequest.model_validate(event["request"]))
    except Exception:
        log.exception("The schedule could not be made")
        finish_job(event["id"], "failed")
        return
    finish_job(event["id"], "done", response.model_dump(mode="json"))
