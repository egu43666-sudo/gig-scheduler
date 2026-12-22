from datetime import datetime, timedelta, timezone

import boto3

session = boto3.Session(profile_name="gig", region_name="us-east-2")

# Test 1: ask Sonnet 5.5 one question
bedrock = session.client("bedrock-runtime")
reply = bedrock.converse(
    modelId="global.anthropic.claude-sonnet-5-5",
    messages=[{"role": "user", "content": [{"text": "Say hello in one short sentence."}]}],
)
for block in reply["output"]["message"]["content"]:
    if "text" in block:
        print("MODEL:", block["text"])

# Test 2: run one web search, only pages from the past 7 days
search = session.client("bedrock-agentcore")
week_ago = datetime.now(timezone.utc) - timedelta(days=7)
found = search.invoke_web_search(
    webSearchId="web-search.v1",
    searchQuery="San Diego events this week",
    maxResults=3,
    filters={"publishedDateFilter": {"publishedAfter": week_ago}},
)
print("SEARCH RESULTS:", len(found["results"]))
for result in found["results"]:
    print("-", result.get("title"), result.get("url"))
