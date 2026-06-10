# Fraud Detector

An AI-assisted fraud case review platform. A Streamlit dashboard backed by an Anthropic Managed Agent that helps banking risk specialists investigate flagged cases, surface key signals, and make faster approve / reject / escalate decisions.

---

## What it does

- **Case queue** — view all open fraud cases sorted by risk score, with SLA countdowns and cluster labels
- **Case detail** — per-case view with AI verdict, feature attribution chart, flagged activity timeline, similar past cases, and decision buttons
- **Analytics** — risk distribution, active fraud clusters, and model confidence breakdown
- **Fraud Agent** — a chat co-pilot on every page. Ask it things like:
  - *"Should I reject C003?"*
  - *"What are the key signals in this case?"*
  - *"Show me all urgent cases"*
  - *"What does cluster F23 mean?"*

The agent reads the full case data, calls local tools to retrieve specific cases and cluster intel, and uses its sandbox to cross-reference patterns across the dataset.

---

## Prerequisites

- Python 3.9 or later
- An Anthropic API key with **Managed Agents** access and sufficient credits
  - Get one at [console.anthropic.com](https://console.anthropic.com)
  - Managed Agents is a beta feature — confirm your account has access before running

---

## Local setup

```bash
# 1. Clone the repo
git clone https://github.com/your-org/fraud-detector.git
cd fraud-detector

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # macOS / Linux
.venv\Scripts\activate           # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Add your API key
cp .env.example .env
# Open .env and set: ANTHROPIC_API_KEY=sk-ant-...

# 5. Run
streamlit run app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Using the agent

1. Open the app — the dashboard loads immediately with mock case data (no API key needed for the UI)
2. In the right-hand panel, click **＋** to create a new agent session
3. Type a question in the chat input — the agent will call tools and stream its response
4. Each session is persisted server-side; use the session picker to resume past investigations

**Example questions to try:**

| Question | What the agent does |
|---|---|
| `Review C003` | Fetches the full case, leads with the top 2–3 signals, gives a recommendation |
| `Should I reject C007?` | Pulls the ATO sequence, compares to similar confirmed cases, recommends rejection |
| `What are all the urgent cases?` | Calls `list_queue` with status=Urgent, summarises each |
| `Explain cluster F23` | Calls `get_cluster_info`, describes the burst-multi-IP fraud pattern |
| `Are there any other F23 cases?` | Uses the sandbox to search cases.json for cluster matches |

---

## Deploying

### Streamlit Community Cloud (free, recommended for demos)

1. Push this repo to a **public** GitHub repository
2. Go to [share.streamlit.io](https://share.streamlit.io) and click **New app**
3. Select your repo and set the main file to `app.py`
4. Under **Advanced settings → Secrets**, add:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
5. Click **Deploy** — you'll get a public URL

### Docker (self-hosted or any cloud)

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
EXPOSE 8501
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

```bash
docker build -t fraud-detector .
docker run -p 8501:8501 -e ANTHROPIC_API_KEY=sk-ant-... fraud-detector
```

### Railway / Render / Fly.io

Connect your GitHub repo, set `ANTHROPIC_API_KEY` as an environment variable, and deploy. All three platforms auto-detect Streamlit.

---

## Replacing the mock data with real cases

The app ships with 7 synthetic fraud cases in `data/cases.json`. To connect real data:

### Option A — Replace the JSON file

Edit `data/cases.json` to match your own case records. Each case must have these fields:

```json
{
  "id": "C001",
  "user": { "name": "...", "country": "...", "flag": "🇺🇸", "accountAge": "...", "email": "..." },
  "riskScore": 82,
  "riskLevel": "high",
  "reason": "...",
  "reasonDetail": "...",
  "status": "Pending",
  "cluster": "F18",
  "clusterLabel": "F18 · device-shift",
  "confidence": 0.74,
  "aiVerdict": "...",
  "aiVerdictTone": "med",
  "aiSummary": "...",
  "sla": "7h 12m",
  "attributes": [{ "name": "...", "value": "...", "weight": 0.34, "dir": "up" }],
  "activity": [{ "time": "14:02", "title": "...", "meta": ["..."], "flag": false }],
  "similar": [{ "id": "C0892", "title": "...", "outcome": "approved", "outcomeTone": "low" }]
}
```

`riskLevel` must be one of: `low`, `med`, `high`, `crit`  
`aiVerdictTone` must be one of: `low`, `med`, `high`, `crit`  
`dir` on attributes: `up` = risk-increasing (red bar), `down` = risk-reducing (green bar)

### Option B — Load from a live source

Replace the data loading in `provided.py` (lines importing `cases.json`) with a database query or API call:

```python
# provided.py — swap this:
_cases_raw = json.loads((DATA / "cases.json").read_text())

# for something like:
import psycopg2, os
conn = psycopg2.connect(os.environ["DATABASE_URL"])
_cases_raw = fetch_open_cases(conn)   # your function
```

The rest of the app — UI, agent tools, chat panel — works unchanged.

---

## Customising the agent

All agent behaviour is in two files:

**`provided.py`** — system prompt and tool schemas  
Change `SYSTEM` to adjust the agent's persona, focus, or output format. Add or remove entries in `TOOLS` to expose different data to the agent.

**`agent.py`** — tool handler logic  
The `handle_tool()` function routes each tool call. Add a new `if name == "your_tool":` block to implement a new tool — e.g. `check_watchlist`, `get_customer_profile`, `freeze_account`.

To add a new tool end-to-end:

1. Add the schema to `TOOLS` in `provided.py`
2. Add a handler branch in `handle_tool()` in `agent.py`
3. The agent will start calling it automatically in new sessions

---

## Project structure

```
fraud-detector/
├── agent.py          # Managed Agents API calls (setup, stream, tools)
├── provided.py       # System prompt, tool schemas, chat panel UI
├── app.py            # Streamlit entry point and Overview page
├── ui.py             # CSS injection, risk badge helpers
├── requirements.txt
├── .env.example
├── assets/
│   └── style.css     # Dark theme tokens
├── data/
│   ├── cases.json    # 7 synthetic fraud cases
│   └── clusters.json # Fraud cluster definitions (F09, F11, F14, F18, F23, F31)
└── pages/
    ├── 1_Queue.py    # Case queue with filters and risk badges
    ├── 2_Case.py     # Case detail: attribution, timeline, actions
    └── 3_Analytics.py# Risk distribution, cluster breakdown, confidence charts
```

---

## Dependencies

| Package | Version | Purpose |
|---|---|---|
| `anthropic` | ≥ 0.97.0 | Managed Agents API client |
| `streamlit` | ≥ 1.40.0 | Web UI framework |
| `plotly` | ≥ 5.20.0 | Charts |
| `python-dotenv` | ≥ 1.0.0 | `.env` file loading |
