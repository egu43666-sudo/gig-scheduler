from datetime import datetime, timedelta, timezone

from botocore.config import Config

from aws import session

MAX_TEXT = 4000  # characters kept per page, to limit what the agent has to read

# Allow enough connections for all the searches to run at once
client = session.client("bedrock-agentcore", config=Config(max_pool_connections=25))


def web_search(query: str, days: int) -> list[dict]:
    """Search the web, keeping only pages published in the last `days` days."""
    oldest = datetime.now(timezone.utc) - timedelta(days=days)
    response = client.invoke_web_search(
        webSearchId="web-search.v1",
        searchQuery=query,
        maxResults=5,
        filters={"publishedDateFilter": {"publishedAfter": oldest}},
    )
    return [
        {
            "title": result.get("title"),
            "url": result["url"],
            "published": str(result.get("publishedAt", "unknown")),
            "text": result.get("text", "")[:MAX_TEXT],
        }
        for result in response["results"]
        if result.get("url")
    ]


def forecast_search(query: str) -> list[dict]:
    """Weather, events, traffic, travel and worker supply. Past 7 days only."""
    return web_search(query, days=7)


def calendar_search(query: str) -> list[dict]:
    """School breaks, concerts and games announced months ahead. Past 12 months."""
    return web_search(query, days=365)


def pay_search(query: str) -> list[dict]:
    """Hourly pay for a gig. Past 12 months."""
    return web_search(query, days=365)
