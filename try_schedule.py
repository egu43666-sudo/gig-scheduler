import json
from pathlib import Path

from categorize import Categories
from models import ScheduleRequest
from research import Research
from schedule import Plan, find_problems, schedule

# Use the results that try_research.py saved, so this doesn't search the web again
saved = json.loads(Path("saved.json").read_text())
request = ScheduleRequest.model_validate(saved["request"])
categories = Categories.model_validate(saved["categories"])
found = Research.model_validate(saved["research"])

# Test 1: a plan that overlaps on purpose must be rejected
block = {"date": request.week_start, "gig": request.gigs[0], "demand_score": 1.0, "reason": "test"}
bad_plan = Plan(blocks=[
    {**block, "start": "09:00", "end": "12:00"},
    {**block, "start": "11:00", "end": "14:00"},
])
print("OVERLAP TEST:", find_problems(bad_plan, request, found) or "FAILED, nothing was caught")

# Test 2: plan the real week
print("Agent 3 is planning the week of", request.week_start)
response = schedule(request, categories, found)

for block in response.schedule:
    print()
    print(f"{block.date:%a %b %d} {block.start:%H:%M}-{block.end:%H:%M} {block.gig}: ${block.expected_income:.2f}")
    print(f"  {block.reason}")

print()
print(f"TOTAL: ${response.total_income:.2f}")
print(response.note)
