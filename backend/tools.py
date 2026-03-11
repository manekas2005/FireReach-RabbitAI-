"""
FireReach Tools – Three deterministic tools called by the agent.

Tool 1: tool_signal_harvester  – Collects company signals via Tavily Search
Tool 2: tool_research_analyst   – Generates account brief via Groq LLM
Tool 3: tool_outreach_automated_sender – Writes + sends outreach email
"""

import os
import json
import logging
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("firereach.tools")

# ---------------------------------------------------------------------------
# TOOL 1 – Signal Harvester
# ---------------------------------------------------------------------------

def tool_signal_harvester(company_name: str) -> dict:
    """
    Collect growth signals for a company using Tavily Search API.
    Returns a structured signals dict with 10 keys.
    """
    from tavily import TavilyClient

    tavily = TavilyClient(api_key=os.environ["TAVILY_API_KEY"])

    queries = {
        "funding_rounds": f"{company_name} funding round investment 2024 2025",
        "leadership_changes": f"{company_name} CEO CTO executive hire leadership change 2024 2025",
        "hiring_trends": f"{company_name} hiring jobs engineers site:linkedin.com OR site:greenhouse.io OR site:lever.co",
        "website_activity": f"{company_name} new product launch feature announcement site:{company_name.lower().replace(' ', '')}.com",
        "g2_category_trends": f"{company_name} software category G2 review trend 2024 2025",
        "competitor_tool_churn": f"{company_name} customers switching competitor product alternative 2024",
        "keyword_search_intent": f"{company_name} buying intent search trend security compliance training",
        "social_mentions": f"{company_name} site:twitter.com OR site:reddit.com OR site:linkedin.com mention news 2025",
        "tech_stack_changes": f"{company_name} technology stack migration AWS Azure cloud infrastructure 2024 2025",
        "product_usage_signals": f"{company_name} product growth usage metrics customers 2024 2025",
    }

    signals = {}
    for key, query in queries.items():
        try:
            result = tavily.search(
                query=query,
                search_depth="basic",
                max_results=3,
                include_answer=True,
            )
            # Use Tavily's synthesised answer if present, else join snippets
            if result.get("answer"):
                signals[key] = result["answer"]
            elif result.get("results"):
                snippets = [r.get("content", "")[:200] for r in result["results"][:2]]
                signals[key] = " | ".join(snippets) if snippets else "No data found."
            else:
                signals[key] = "No data found."
        except Exception as exc:
            logger.warning("Tavily query failed for %s: %s", key, exc)
            signals[key] = f"Search unavailable: {exc}"

    logger.info("Signal harvesting complete for %s", company_name)
    return signals


# ---------------------------------------------------------------------------
# TOOL 2 – Research Analyst
# ---------------------------------------------------------------------------

def tool_research_analyst(company_name: str, icp: str, signals: dict) -> str:
    """
    Use Groq LLM to generate a two-paragraph Account Brief
    explaining why the company is a good target.
    """
    from groq import Groq

    client = Groq(api_key=os.environ["GROQ_API_KEY"])

    signals_text = "\n".join(f"- {k}: {v}" for k, v in signals.items())

    prompt = f"""You are an expert account researcher for a GTM team.

ICP (Ideal Customer Profile):
{icp}

Target Company: {company_name}

Collected Signals:
{signals_text}

Write a concise two-paragraph Account Brief:
Paragraph 1: Why is this company a good outreach target RIGHT NOW? Reference specific signals.
Paragraph 2: What strategic pain points align with the ICP offering? Be concrete and signal-driven.

Do NOT use generic language. Every sentence must reference a real observed signal.
Keep the total response under 200 words."""

    response = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        temperature=0.4,
        max_tokens=400,
    )

    brief = response.choices[0].message.content.strip()
    logger.info("Account brief generated for %s", company_name)
    return brief


# ---------------------------------------------------------------------------
# TOOL 3 – Outreach Automated Sender
# ---------------------------------------------------------------------------

def tool_outreach_automated_sender(
    company_name: str,
    target_email: str,
    account_brief: str,
    signals: dict,
) -> dict:
    """
    Generate a personalized outreach email via Groq LLM and send it via Resend.
    Returns {status, email_subject, email_body}.
    """
    import resend
    from groq import Groq

    groq_client = Groq(api_key=os.environ["GROQ_API_KEY"])
    resend.api_key = os.environ["RESEND_API_KEY"]
    from_email = os.environ["RESEND_FROM_EMAIL"]

    # ── 1. Generate the email with Groq ─────────────────────────────────────
    signals_text = "\n".join(f"- {k}: {v}" for k, v in signals.items())

    gen_prompt = f"""You are an expert SDR writing a highly personalized cold outreach email.

Account Brief:
{account_brief}

Collected Signals:
{signals_text}

Target Company: {company_name}

Rules:
- Write a subject line AND a complete email body (separated by "---")
- First line must be the subject line (no "Subject:" prefix, just the text)
- Then "---"
- Then the email body (under 150 words)
- Reference at least 2 specific signals from the list above
- Tone: confident, conversational, human – NOT salesy
- End with a soft CTA (e.g. "Would a quick 15-min chat make sense?")
- No templates, no filler phrases like "Hope this finds you well"

Format:
<subject line here>
---
<email body here>"""

    gen_response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": gen_prompt}],
        temperature=0.6,
        max_tokens=500,
    )

    raw = gen_response.choices[0].message.content.strip()

    # ── 2. Parse subject and body ────────────────────────────────────────────
    if "---" in raw:
        parts = raw.split("---", 1)
        email_subject = parts[0].strip()
        email_body = parts[1].strip()
    else:
        lines = raw.split("\n", 1)
        email_subject = lines[0].strip()
        email_body = lines[1].strip() if len(lines) > 1 else raw

    # Clean up any accidental "Subject:" prefix
    if email_subject.lower().startswith("subject:"):
        email_subject = email_subject[8:].strip()

    # ── 3. Send via Resend ───────────────────────────────────────────────────
    html_body = email_body.replace("\n\n", "</p><p>").replace("\n", "<br>")
    html_body = f"<p>{html_body}</p>"

    try:
        send_response = resend.Emails.send({
            "from": from_email,
            "to": [target_email],
            "subject": email_subject,
            "html": html_body,
            "text": email_body,
        })
        status = "sent"
        logger.info(
            "Email sent to %s | Resend ID: %s",
            target_email,
            send_response.get("id", "unknown"),
        )
    except Exception as exc:
        logger.error("Failed to send email via Resend: %s", exc)
        status = f"failed: {exc}"

    return {
        "status": status,
        "email_subject": email_subject,
        "email_body": email_body,
    }
