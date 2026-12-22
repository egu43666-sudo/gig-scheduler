import logging
import time

from categorize import categorize
from models import ScheduleRequest, ScheduleResponse
from research import research
from schedule import schedule

logging.basicConfig()
log = logging.getLogger("gig-scheduler")
log.setLevel(logging.INFO)


def run(request: ScheduleRequest) -> ScheduleResponse:
    """The whole app: one request in, one schedule out."""
    categories = timed("categorize", categorize, request)
    found = timed("research", research, request, categories)
    return timed("schedule", schedule, request, categories, found)


def timed(name, step, *inputs):
    """Run one step, and log when it starts, ends or fails."""
    log.info("%s started", name)
    start = time.monotonic()
    try:
        result = step(*inputs)
    except Exception as error:
        log.error("%s failed after %.1f seconds: %s", name, time.monotonic() - start, type(error).__name__)
        raise
    log.info("%s finished in %.1f seconds", name, time.monotonic() - start)
    return result
