import sys

from categorize import categorize
from models import ScheduleRequest

gigs = sys.argv[1:] or ["rideshare", "tutoring", "furniture assembly"]
request = ScheduleRequest(metro="San Diego, CA", gigs=gigs)
print("Planning the week of", request.week_start, "- this can take a minute...")

categories = categorize(request)
for item in categories.gigs:
    print()
    print(item.gig.upper())
    for factor in item.factors:
        print(f"  {factor.name} {factor.effect} income: {factor.reason}")

print()
print("SEARCHES")
for query in categories.search_queries:
    print(" ", query)
