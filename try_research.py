import json
import sys
from pathlib import Path

from categorize import categorize
from models import ScheduleRequest
from research import research

gigs = sys.argv[1:] or ["rideshare", "tutoring", "furniture assembly"]
request = ScheduleRequest(metro="San Diego, CA", gigs=gigs)
print("Planning the week of", request.week_start)

print("Agent 1 is choosing what to look up...")
categories = categorize(request)
print("Agent 2 is searching the web. This can take a few minutes...")
found = research(request, categories)

# Save everything so try_schedule.py can use it without searching again
Path("saved.json").write_text(json.dumps({
    "request": request.model_dump(mode="json"),
    "categories": categories.model_dump(mode="json"),
    "research": found.model_dump(mode="json"),
}, indent=2))

print()
print("FINDINGS")
for finding in sorted(found.findings, key=lambda item: item.date):
    print(f"  {finding.date:%a %b %d} {finding.factor}: {finding.detail}")
    print(f"    {finding.source_url}")

print()
print("PAY PER HOUR")
for item in found.pay:
    label = " (estimate)" if item.is_estimate else ""
    print(f"  {item.gig}: ${item.low:.2f} to ${item.high:.2f}{label}")
    if item.source_url:
        print(f"    {item.source_url}")

print()
print("NOT FOUND")
for item in found.not_found:
    print(" ", item)
