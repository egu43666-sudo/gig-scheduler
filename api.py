"""The fast Lambda. API Gateway calls it, and it answers right away."""
import json
import os

from pydantic import ValidationError

from aws import session
from jobs import create_job, finish_job, get_job
from models import ScheduleRequest

lambda_client = session.client("lambda")


def handler(event, context):
    if event["httpMethod"] == "POST":
        return start(event.get("body") or "{}")
    return check(event["pathParameters"]["id"])


def start(body: str) -> dict:
    """POST /schedules: check the request, start the worker, and return an ID."""
    try:
        request = ScheduleRequest.model_validate_json(body)
    except ValidationError as error:
        problems = [
            f"{'.'.join(str(part) for part in problem['loc']) or 'request'}: {problem['msg']}"
            for problem in error.errors()
        ]
        return reply(400, {"error": "Bad request", "problems": problems})

    job_id = create_job()
    try:
        lambda_client.invoke(
            FunctionName=os.environ["WORKER_NAME"],
            InvocationType="Event",  # start it and don't wait for it to finish
            Payload=json.dumps({"id": job_id, "request": request.model_dump(mode="json")}),
        )
    except Exception:
        finish_job(job_id, "failed")
        raise
    return reply(202, {"id": job_id, "status": "working"})


def check(job_id: str) -> dict:
    """GET /schedules/{id}: return the status, and the schedule once it is done."""
    job = get_job(job_id)
    if job is None:
        return reply(404, {"error": "No schedule with that ID"})
    return reply(200, job)


def reply(status: int, body: dict) -> dict:
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }
