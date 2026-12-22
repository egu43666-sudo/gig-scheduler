import boto3
from botocore.exceptions import ClientError

session = boto3.Session(profile_name="gig", region_name="us-east-2")
bedrock = session.client("bedrock-runtime")

models = [
    "global.anthropic.claude-sonnet-4-6",
    "global.anthropic.claude-sonnet-4-5-20250929-v1:0",
    "global.anthropic.claude-haiku-4-5-20251001-v1:0",
]

for model in models:
    try:
        bedrock.converse(
            modelId=model,
            messages=[{"role": "user", "content": [{"text": "Say hello."}]}],
            inferenceConfig={"maxTokens": 50},
        )
        print("WORKS: ", model)
    except ClientError as error:
        print("FAILED:", model, "-", error.response["Error"]["Message"])

try:
    found = session.client("bedrock-agentcore").invoke_web_search(
        webSearchId="web-search.v1",
        searchQuery="San Diego events this week",
        maxResults=3,
    )
    print("WORKS:  web search,", len(found["results"]), "results")
except ClientError as error:
    print("FAILED: web search -", error.response["Error"]["Message"])
