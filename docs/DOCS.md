# FireReach – Autonomous Outreach Engine
## Documentation

---

## 1. Logic Flow

```
User Input (ICP + Company + Email)
            │
            ▼
┌─────────────────────────────┐
│     FireReach Agent         │
│   (Groq LLaMA 3 + Tools)    │
└────────────┬────────────────┘
             │
             ▼  TOOL 1
┌─────────────────────────────┐
│   tool_signal_harvester     │◄── Tavily Search API
│  Captures 10 growth signals │    (live web search)
└────────────┬────────────────┘
             │ signals: { funding_rounds, hiring_trends, … }
             ▼  TOOL 2
┌─────────────────────────────┐
│   tool_research_analyst     │◄── Groq LLaMA 3
│  Generates Account Brief    │    (signal + ICP analysis)
└────────────┬────────────────┘
             │ account_brief: "Two-paragraph strategic summary"
             ▼  TOOL 3
┌─────────────────────────────┐
│ tool_outreach_automated_    │◄── Groq LLaMA 3 (email gen)
│         sender              │◄── Resend API   (email send)
│ Writes + Sends the Email    │
└────────────┬────────────────┘
             │
             ▼
  API Response → React Dashboard
  { signals, account_brief, email_sent, email_subject, email_body }
```

---

## 2. Tool Schemas

### Tool 1 — `tool_signal_harvester`

**Purpose:** Collect deterministic, live growth signals via Tavily Search.

**Input:**
```json
{
  "company_name": "Stripe"
}
```

**Output:**
```json
{
  "funding_rounds": "Stripe raised $694M Series I in 2023…",
  "leadership_changes": "New CTO hired in Q4 2024…",
  "hiring_trends": "Actively hiring 80+ engineers on LinkedIn…",
  "website_activity": "Launched Stripe Financial Connections v2…",
  "g2_category_trends": "Leading payment processing category on G2…",
  "competitor_tool_churn": "Merchants switching from PayPal to Stripe…",
  "keyword_search_intent": "High search intent for 'Stripe security'…",
  "social_mentions": "High Twitter/LinkedIn engagement on compliance…",
  "tech_stack_changes": "Migrating services to AWS EKS…",
  "product_usage_signals": "500K+ developers using Stripe APIs…"
}
```

---

### Tool 2 — `tool_research_analyst`

**Purpose:** Analyse signals against ICP and produce an Account Brief.

**Input:**
```json
{
  "company_name": "Stripe",
  "icp": "We sell cybersecurity training to Series B startups.",
  "signals": { "...tool 1 output..." }
}
```

**Output:** Plain text — two paragraphs:
```
Paragraph 1: Why is the company a good target right now? (signal-grounded)
Paragraph 2: What pain points align with the ICP? (concrete and strategic)
```

---

### Tool 3 — `tool_outreach_automated_sender`

**Purpose:** Write a personalised email grounded in real signals, then send it via Resend.

**Input:**
```json
{
  "company_name": "Stripe",
  "target_email": "cto@stripe.com",
  "account_brief": "...tool 2 output...",
  "signals": { "...tool 1 output..." }
}
```

**Output:**
```json
{
  "status": "sent",
  "email_subject": "Stripe's rapid hiring surge caught my eye",
  "email_body": "Hi [Name],\n\nI noticed Stripe added 80+ engineers…"
}
```

---

## 3. Agent System Prompt

```
You are FireReach Agent – an autonomous GTM intelligence agent.

Your sole purpose: research accounts and execute outreach automatically.

MANDATORY TOOL SEQUENCE (never deviate):
1. tool_signal_harvester  – collect REAL company signals using live APIs
2. tool_research_analyst  – analyse signals against the ICP; produce Account Brief
3. tool_outreach_automated_sender – generate personalised email and send it

RULES:
- Always begin with tool_signal_harvester. Never invent signals.
- Always call tool_research_analyst second using the signals just collected.
- Only call tool_outreach_automated_sender AFTER the account brief is ready.
- Emails MUST reference specific signals; generic templates are forbidden.
- Think step-by-step before each tool call.
- After all three tools complete, summarise what was done (no additional tool calls).
```

---

## 4. API Reference

### `POST /run-fire-reach`

**Request:**
```json
{
  "icp": "We sell cybersecurity training to Series B startups.",
  "company": "Stripe",
  "email": "cto@stripe.com"
}
```

**Response:**
```json
{
  "signals": { "...10 signal fields..." },
  "account_brief": "Two-paragraph account analysis…",
  "email_sent": true,
  "email_subject": "Stripe's rapid hiring caught my eye",
  "email_body": "Hi [Name], I noticed Stripe recently…"
}
```

### `GET /health`
Returns `{"status": "ok", "service": "FireReach"}`

---

## 5. Environment Variables

| Variable | Description | Source |
|---|---|---|
| `GROQ_API_KEY` | Groq LLaMA 3 API key | console.groq.com |
| `TAVILY_API_KEY` | Tavily Search API key | app.tavily.com |
| `RESEND_API_KEY` | Resend email API key | resend.com |
| `RESEND_FROM_EMAIL` | Verified sender email | resend.com → Domains |

---

## 6. Local Development

### Prerequisites
- Python 3.10+
- Node.js 18+
- API keys for Groq, Tavily, Resend

### Backend Setup
```bash
cd backend

# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate      # Windows
# source venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
copy .env.example .env
# Edit .env and fill in your API keys

# 4. Start the server
uvicorn main:app --reload --port 8000
```

API docs available at: http://localhost:8000/docs

### Frontend Setup
```bash
cd frontend

# 1. Install dependencies
npm install

# 2. Start the dev server
npm run dev
```

Dashboard available at: http://localhost:5173

---

## 7. Deployment

### Backend → Render

1. Push to GitHub
2. New **Web Service** on [render.com](https://render.com)
3. **Environment:** Python 3
4. **Build Command:** `pip install -r requirements.txt`
5. **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Add all 4 environment variables in Render dashboard
7. Set `VITE_API_URL` on the frontend to your Render URL

### Frontend → Vercel

```bash
cd frontend
npm run build
```

1. Push `frontend/` to GitHub
2. Import on [vercel.com](https://vercel.com)
3. Framework: **Vite**
4. Add environment variable: `VITE_API_URL=https://your-render-app.onrender.com`
5. Deploy

---

## 8. Project Structure

```
RabbitAI/
├── backend/
│   ├── main.py           # FastAPI app + /run-fire-reach endpoint
│   ├── agent.py          # Groq agentic loop with function calling
│   ├── tools.py          # 3 FireReach tools (harvest/analyse/send)
│   ├── schemas.py        # Pydantic request/response models
│   ├── requirements.txt  # Python dependencies
│   └── .env.example      # Environment variable template
│
├── frontend/
│   ├── src/
│   │   ├── App.jsx       # Main React dashboard
│   │   ├── App.css       # Premium dark UI styles
│   │   ├── index.css     # Global styles + CSS variables
│   │   └── main.jsx      # React entry point
│   ├── index.html        # HTML shell
│   ├── vite.config.js    # Vite configuration
│   └── package.json      # Node dependencies
│
└── docs/
    └── DOCS.md           # This file
```
