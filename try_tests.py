"""Step 9 tests. Run one at a time, for example: python try_tests.py hours"""
import sys

import search
from app import run
from models import ScheduleRequest, ScheduleResponse

SAN_DIEGO = {
    "metro": "San Diego, CA",
    "gigs": ["rideshare", "tutoring", "furniture assembly"],
    "work_hours": {"start": "09:00", "end": "17:00"},
}


# ---------- The tests: each one changes one thing about the San Diego request ----------

def hours():
    """Work only 9 to 11, so no block may fall outside those hours."""
    request, response = make({"work_hours": {"start": "09:00", "end": "11:00"}})
    outside = [
        block for block in response.schedule
        if block.start < request.work_hours.start or block.end > request.work_hours.end
    ]
    check("every block is between 9 and 11", not outside)


def unknown():
    """A gig nobody has pay for must be marked as an estimate, or not scheduled."""
    gig = "dragon grooming"
    _, response = make({"gigs": ["rideshare", gig]})
    is_estimate = all(pay.is_estimate for pay in response.pay_rates if pay.gig == gig)
    is_scheduled = any(block.gig == gig for block in response.schedule)
    check("dragon grooming is an estimate or gets no work", is_estimate or not is_scheduled)


def nosearch():
    """With no search results, the plan must not contain invented events."""
    search.web_search = lambda query, days: []  # replace the real search with an empty one
    _, response = make({})
    pay = {item.gig: item.hourly_pay for item in response.pay_rates}
    normal = [
        abs(block.expected_income - length(block) * pay[block.gig]) < 0.02
        for block in response.schedule
    ]
    check("no forecasts were used", not response.forecasts)
    check("every pay rate is an estimate", all(item.is_estimate for item in response.pay_rates))
    check("every block uses normal demand (1.0)", all(normal))
    check("the gaps are listed", bool(response.not_found))


def metro():
    """A different city must get its own events."""
    _, response = make({"metro": "Chicago, IL"})
    text = " ".join(forecast.effect for forecast in response.forecasts)
    check("at least one forecast was used", bool(response.forecasts))
    check("no forecast mentions San Diego", "San Diego" not in text)


def same():
    """Send the same request three times and compare the totals."""
    totals = [make({})[1].total_income for _ in range(3)]
    print()
    print("Totals:", ", ".join(f"${total:.2f}" for total in totals))
    print(f"Difference between highest and lowest: ${max(totals) - min(totals):.2f}")


# ---------- Helpers ----------

def make(changes: dict) -> tuple[ScheduleRequest, ScheduleResponse]:
    """Run the whole app on the San Diego request with some changes, and print the plan."""
    request = ScheduleRequest.model_validate({**SAN_DIEGO, **changes})
    response = run(request)

    print()
    print(f"{request.metro}, week of {request.week_start}")
    for block in response.schedule:
        print(f"  {block.date:%a %b %d} {block.start:%H:%M}-{block.end:%H:%M} {block.gig}: ${block.expected_income:.2f}")
    print("Pay:")
    for pay in response.pay_rates:
        print(f"  {pay.gig}: ${pay.hourly_pay:.2f}{' (estimate)' if pay.is_estimate else ''}")
        for link in [pay.source_url, *pay.more_sources]:
            if link:
                print(f"    {link}")
    print("Forecasts used:")
    for forecast in response.forecasts:
        print(f"  {forecast.date} {forecast.effect}")
        print(f"    {forecast.source_url}")
    print("Not found:", len(response.not_found))

    # The simple plan: the best-paid gig in every hour, at normal demand
    best = max(response.pay_rates, key=lambda pay: pay.hourly_pay)
    simple = best.hourly_pay * length(request.work_hours) * 5
    print(f"TOTAL: ${response.total_income:.2f}")
    print(f"Simple plan (only {best.gig}, normal demand): ${simple:.2f}")
    return request, response


def length(times) -> float:
    """Hours between start and end."""
    minutes = (times.end.hour - times.start.hour) * 60 + times.end.minute - times.start.minute
    return minutes / 60


def check(name: str, passed: bool) -> None:
    print("PASS" if passed else "FAIL", "-", name)


TESTS = {"hours": hours, "unknown": unknown, "nosearch": nosearch, "metro": metro, "same": same}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in TESTS:
        sys.exit(f"Choose one test: {', '.join(TESTS)}")
    TESTS[sys.argv[1]]()
