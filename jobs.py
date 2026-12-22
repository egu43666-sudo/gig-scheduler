"""Keeps track of each schedule in the DynamoDB table: working, done or failed."""
import json
import os
import time
import uuid

from aws import session

KEEP_FOR = 14 * 24 * 60 * 60  # 14 days
TIME_LIMIT = 11 * 60  # the worker stops after 10 minutes, so by now it must have failed

table = session.resource("dynamodb").Table(os.environ["TABLE_NAME"])


def create_job() -> str:
    job_id = str(uuid.uuid4())
    now = int(time.time())
    table.put_item(Item={
        "id": job_id,
        "status": "working",
        "started_at": now,
        "expires_at": now + KEEP_FOR,  # DynamoDB deletes the job after this
    })
    return job_id


def finish_job(job_id: str, status: str, result: dict | None = None) -> None:
    table.update_item(
        Key={"id": job_id},
        UpdateExpression="SET #status = :status, #result = :result",
        ExpressionAttributeNames={"#status": "status", "#result": "result"},
        ExpressionAttributeValues={":status": status, ":result": json.dumps(result)},
    )


def get_job(job_id: str) -> dict | None:
    """Return the job's id, status and schedule, or None if there is no such job."""
    item = table.get_item(Key={"id": job_id}).get("Item")
    if item is None:
        return None

    status = item["status"]
    if status == "working" and time.time() - int(item["started_at"]) > TIME_LIMIT:
        status = "failed"

    job = {"id": job_id, "status": status}
    if status == "done":
        job["schedule"] = json.loads(item["result"])
    if status == "failed":
        job["error"] = "The schedule could not be made. Please try again."
    return job
