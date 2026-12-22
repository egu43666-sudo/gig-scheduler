# Gig scheduler

**Plans a week of gig work that aims for the most income.** Tell Claude your city, your gigs and your free hours. Three AI agents look up hourly pay, weather, events and holidays, then choose the best gig for each part of the week. It runs serverless on AWS, and you can use it through a REST API or by asking Claude, which connects to it as a remote MCP server.

## How it works

```mermaid
flowchart LR
    Claude([Claude<br/>custom connector]) -->|MCP over HTTPS<br/>x-api-key| APIGW
    Client([REST client<br/>Postman]) -->|x-api-key| APIGW[API Gateway]

    subgraph AWS [AWS account, us-east-2]
        APIGW -->|/mcp| Mcp[MCP server<br/>Lambda, Java]
        APIGW -->|POST /schedules<br/>GET /schedules/id| Api[Schedule API<br/>Lambda, Python]
        Mcp -->|invokes directly<br/>and waits| Api
        Api -->|starts,<br/>doesn't wait| Worker[Worker<br/>Lambda, Python<br/>runs the 3 agents]
        Api -->|create and read job| Jobs[(DynamoDB<br/>jobs, kept 14 days)]
        Worker -->|save schedule| Jobs
        Worker -->|read Claude API key| SSM[(SSM<br/>Parameter Store)]
        Worker -->|forecasts and pay| Search[AgentCore<br/>web search]
    end

    Worker -->|all three agents| LLM([Claude API<br/>Sonnet 5.5])
```

1. **Ask.** You ask Claude for a week. Claude calls the MCP server at `/mcp`, or you call `POST /schedules` from Postman. API Gateway checks the `x-api-key` either way.
2. **Start.** The MCP server turns Claude's tool call into a call to the Schedule API Lambda. That Lambda saves a "working" job in DynamoDB, starts the Worker, and returns an ID right away.
3. **Plan.** The Worker runs three agents in order: Categorize, Research and Schedule. All three use the Claude API. Research also uses AgentCore web search for forecasts and pay.
4. **Save.** The Worker saves the finished schedule in DynamoDB, where it stays for about 14 days.
5. **Check.** Claude or Postman asks for the ID, and the Schedule API Lambda reads the job from DynamoDB.

### The three agents

| Agent | File | What it does |
|---|---|---|
| Categorize | `categorize.py` | Decides which outside factors (weather, sports, holidays and so on) raise or lower income for each gig, and writes the search queries |
| Research | `research.py` | Searches the web for what is happening that week and what each gig pays |
| Schedule | `schedule.py` | Picks a gig and a demand score for each block of time |

The agents make the judgment calls. Plain Python checks their work and does the math:

- **Income** is hours × hourly pay × demand score. A score of 1.0 is a normal hour, and scores run from 0.5 to 1.5.
- **Links** that didn't come from a real search are dropped.
- **Pay** is averaged over every usable page. If there is none, the agent's low guess is used and marked as an estimate.
- **Plans** that overlap, fall outside working hours or have blocks under 2 hours are sent back once to be fixed.

## Tech stack

| Area | Choice |
|---|---|
| Agents | Python 3.14, Strands Agents, Claude Sonnet 5.5 through the Claude API |
| Web search | Amazon Bedrock AgentCore |
| MCP server | Java 21, JSON-RPC 2.0 over HTTPS |
| Compute | AWS Lambda, three functions |
| Storage | Amazon DynamoDB, SSM Parameter Store for the Claude API key |
| API | Amazon API Gateway (REST), API key and usage plan |
| Infrastructure as code | AWS SAM (`template.yaml`) |

## API

Every request needs the `x-api-key` header.

```bash
API=https://<api-id>.execute-api.us-east-2.amazonaws.com/demo
KEY=<your-api-key>

# Start a schedule. Returns 202 with an ID.
curl -X POST "$API/schedules" -H "x-api-key: $KEY" -H "Content-Type: application/json" \
  -d '{"metro": "San Diego, CA", "gigs": ["rideshare", "tutoring"], "work_hours": {"start": "09:00", "end": "17:00"}}'

# Check on it. The status is working, done or failed.
curl "$API/schedules/<id>" -H "x-api-key: $KEY"
```

`work_hours` defaults to 08:00 to 18:00. `week_start` must be a Monday and defaults to next week.

The MCP server at `/mcp` has two tools: `start_gig_schedule` and `get_gig_schedule`.

## Deploy your own

You need an AWS account, the AWS CLI, the AWS SAM CLI, Python 3.14, Java 21, Maven and a Claude API key. The code expects an AWS CLI profile named `gig` and the `us-east-2` region.

1. Store the Claude API key:

   ```bash
   read -rs CLAUDE_KEY
   aws ssm put-parameter --profile gig --region us-east-2 --type SecureString \
     --name /gig-scheduler/anthropic-api-key --value "$CLAUDE_KEY"
   ```

2. Build and deploy:

   ```bash
   sam build
   eval "$(aws configure export-credentials --profile gig --format env)"
   sam deploy
   ```

3. Copy the API key value from the API Gateway console, under **API keys**.
4. In Claude, add a custom connector with the `McpServerUrl` output, and send the key as an `x-api-key` header.

## Tests

```bash
# MCP server: 9 JUnit tests, no AWS needed
cd mcp && mvn test
```

The `try_*.py` scripts run the agents for real, so they use Claude credit:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
python try_tests.py hours   # or unknown, nosearch, metro, same
```

## Limitations

- It's a single-user demo. Anyone with the API key can start schedules, which cost Claude credit.
- Income is an estimate before fuel, fees and tax. Three identical requests gave totals about 7% apart.
- Demand scores are Claude's judgment. Links are checked to be real search results, but not that the page supports the claim.
- Schedules are deleted after about 14 days.

## License

[MIT](LICENSE)
