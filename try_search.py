from models import next_monday
from search import forecast_search, pay_search


def show(name: str, results: list[dict]) -> None:
    print()
    print(f"{name}: {len(results)} results")
    for result in results:
        print()
        print("  Title:    ", result["title"])
        print("  Link:     ", result["url"])
        print("  Published:", result["published"])
        print("  Text:     ", result["text"][:200].replace("\n", " "))


monday = next_monday().strftime("%B %d %Y")
show("FORECAST SEARCH", forecast_search(f"San Diego weather forecast week of {monday}"))
show("PAY SEARCH", pay_search("rideshare driver hourly pay San Diego"))
