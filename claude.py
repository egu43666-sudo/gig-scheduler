from strands.models import CacheConfig
from strands.models.anthropic import AnthropicModel

from aws import on_lambda, session

MODEL_ID = "claude-sonnet-5-5"
KEY_NAME = "/gig-scheduler/anthropic-api-key"


def claude_model() -> AnthropicModel:
    # Closing each connection when it finishes avoids "Event loop is closed" messages.
    client_args = {"default_headers": {"Connection": "close"}}

    # On the Mac, the library finds your Claude sign-in. On Lambda, read the key AWS stores for us.
    if on_lambda:
        stored = session.client("ssm").get_parameter(Name=KEY_NAME, WithDecryption=True)
        client_args["api_key"] = stored["Parameter"]["Value"]

    # Caching makes it cheaper to re-read earlier messages while an agent uses tools.
    return AnthropicModel(
        client_args=client_args,
        model_id=MODEL_ID,
        max_tokens=16000,
        cache_config=CacheConfig(),
    )
