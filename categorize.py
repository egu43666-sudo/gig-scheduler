from datetime import timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, Field
from strands import Agent

from claude import claude_model
from models import ScheduleRequest


# ---------- What the agent must return ----------

FactorName = Literal[
    "weather", "worker supply", "traffic", "sports",
    "concerts", "other events", "travel", "holidays",
]


class Factor(BaseModel):
    name: FactorName
    effect: Literal["raises", "lowers"]
    reason: str


class GigFactors(BaseModel):
    gig: str
    factors: list[Factor] = Field(min_length=1)


class Categories(BaseModel):
    gigs: list[GigFactors]
    search_queries: list[Annotated[str, Field(max_length=200)]] = Field(min_length=1, max_length=8)


# ---------- The agent ----------

SYSTEM_PROMPT = """
You help plan a week of gig work. For each gig, decide which outside factors
are likely to change how much a worker earns that week.

Rules:
- Use only the factors in the output format. "holidays" includes school breaks.
- Include only factors that really matter for that gig.
- Say whether each factor raises or lowers income, with a one-sentence reason.
- If a factor works both ways, choose the stronger effect. The reason must support that effect.
- Return every gig exactly once, with its name spelled as given.
- Write up to 8 web search queries to find out what will happen that week.
- If several gigs need the same information, share one search between them.
- Put the metro area and the dates in every query.
- Keep every query under 200 characters.
"""


def categorize(request: ScheduleRequest) -> Categories:
    dates = [request.week_start + timedelta(days=n) for n in range(5)]
    agent = Agent(
        model=claude_model(),
        system_prompt=SYSTEM_PROMPT,
        callback_handler=None,
    )
    result = agent(
        f"Metro area: {request.metro}\n"
        f"Gigs: {', '.join(request.gigs)}\n"
        f"Dates: {', '.join(day.strftime('%A %B %d, %Y') for day in dates)}",
        structured_output_model=Categories,
    )
    categories = result.structured_output

    if sorted(item.gig for item in categories.gigs) != sorted(request.gigs):
        raise ValueError("The agent's gigs don't match the gigs in the request")
    return categories
