"""
FireReach Agent – Groq LLM with sequential function calling.

The agent ALWAYS follows the 3-tool chain:
  1. tool_signal_harvester  → gather company signals
  2. tool_research_analyst  → generate account brief
  3. tool_outreach_automated_sender → write + send the email

No tool may be skipped and the LLM may not fabricate company data.
"""

import json
import logging
import os
from dotenv import load_dotenv
from groq import Groq

from tools import (
    tool_signal_harvester,
    tool_research_analyst,
    tool_outreach_automated_sender,
)

# Alias so the dispatcher can always resolve by short name too
tool_send_email = tool_outreach_automated_sender

load_dotenv()
logger = logging.getLogger("firereach.agent")

# ---------------------------------------------------------------------------
# Tool definitions (Groq function-calling JSON schemas)
# ---------------------------------------------------------------------------

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "tool_signal_harvester",
            "description": (
                "Collect deterministic growth signals for a company using live search APIs. "
                "ALWAYS call this FIRST. Never skip."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {
                        "type": "string",
                        "description": "The exact name of the target company.",
                    }
                },
                "required": ["company_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "tool_research_analyst",
            "description": (
                "Generate a two-paragraph Account Brief from the collected signals and ICP. "
                "ALWAYS call this SECOND, after tool_signal_harvester."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {"type": "string"},
                    "icp": {
                        "type": "string",
                        "description": "The Ideal Customer Profile provided by the user.",
                    },
                    "signals": {
                        "type": "object",
                        "description": "The signals dict returned by tool_signal_harvester.",
                    },
                },
                "required": ["company_name", "icp", "signals"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "tool_send_email",
            "description": (
                "Generate a personalized outreach email grounded in real signals and send it "
                "automatically. ALWAYS call this THIRD and LAST. "
                "The function name is exactly: tool_send_email"
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "company_name": {"type": "string"},
                    "target_email": {
                        "type": "string",
                        "description": "Recipient email address.",
                    },
                    "account_brief": {
                        "type": "string",
                        "description": "The account brief returned by tool_research_analyst.",
                    },
                    "signals": {
                        "type": "object",
                        "description": "The signals dict returned by tool_signal_harvester.",
                    },
                },
                "required": ["company_name", "target_email", "account_brief", "signals"],
            },
        },
    },
]

# ---------------------------------------------------------------------------
# Tool dispatcher
# ---------------------------------------------------------------------------

def _dispatch_tool(name: str, args: dict, context: dict) -> str:
    """Execute the named tool and return its JSON-serialised result.
    
    Includes fuzzy matching for the email sender tool to handle any
    LLM hallucinations of the tool name.
    """
    # Normalise name: catch ANY hallucinated variant of the email sender
    _name = name.lower().replace("-", "_")
    if _name in ("tool_send_email", "tool_outreach_automated_sender") or \
       ("outreach" in _name or "sender" in _name or "send" in _name):
        _name = "tool_send_email"
    else:
        _name = name  # keep original for signal_harvester / research_analyst

    if _name == "tool_signal_harvester" or name == "tool_signal_harvester":
        result = tool_signal_harvester(**args)
        context["signals"] = result

    elif _name == "tool_research_analyst" or name == "tool_research_analyst":
        if "signals" not in args and "signals" in context:
            args["signals"] = context["signals"]
        result = tool_research_analyst(**args)
        context["account_brief"] = result

    elif _name == "tool_send_email":
        if "signals" not in args and "signals" in context:
            args["signals"] = context["signals"]
        if "account_brief" not in args and "account_brief" in context:
            args["account_brief"] = context["account_brief"]
        result = tool_outreach_automated_sender(**args)
        context["email_result"] = result

    else:
        logger.warning("Unknown tool called: %s — skipping.", name)
        result = {"error": f"Unknown tool: {name}"}

    logger.info("Tool %s dispatched successfully.", name)
    return json.dumps(result)


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """You are FireReach Agent – an autonomous GTM intelligence agent.

Your sole purpose: research accounts and execute outreach automatically.

MANDATORY TOOL SEQUENCE — follow in this exact order, never skip:
1. tool_signal_harvester  – collect REAL company signals via live search APIs
2. tool_research_analyst  – analyse signals against the ICP; produce Account Brief
3. tool_send_email        – generate a personalised email and send it (exact name: tool_send_email)

RULES:
- Always begin with tool_signal_harvester. Never invent signals.
- Always call tool_research_analyst second using the signals just collected.
- Only call tool_send_email (exact name) AFTER the account brief is ready.
- Emails MUST reference specific signals; generic templates are forbidden.
- Think step-by-step before each tool call.
- After all three tools complete, summarise what was done.
"""

# ---------------------------------------------------------------------------
# Agent entry point
# ---------------------------------------------------------------------------

def run_agent(icp: str, company: str, email: str) -> dict:
    """
    Run the FireReach agentic loop.

    Returns:
        {
            signals: dict,
            account_brief: str,
            email_sent: bool,
            email_subject: str,
            email_body: str,
        }
    """
    client = Groq(api_key=os.environ["GROQ_API_KEY"])
    context: dict = {}  # shared state across tool calls

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Run the complete FireReach outreach pipeline.\n\n"
                f"ICP: {icp}\n"
                f"Target Company: {company}\n"
                f"Target Email: {email}\n\n"
                "Follow the mandatory tool sequence exactly: "
                "tool_signal_harvester → tool_research_analyst → tool_send_email."
            ),
        },
    ]

    max_iterations = 10
    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        logger.info("Agent iteration %d", iteration)

        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=messages,
            tools=TOOL_DEFINITIONS,
            tool_choice="auto",
            temperature=0.2,
            max_tokens=1024,
        )

        message = response.choices[0].message

        # Append assistant turn to history
        messages.append(message)

        # No tool calls → agent is done
        if not message.tool_calls:
            logger.info("Agent finished after %d iterations.", iteration)
            break

        # Dispatch each requested tool call
        for tool_call in message.tool_calls:
            fn_name = tool_call.function.name
            try:
                fn_args = json.loads(tool_call.function.arguments)
            except json.JSONDecodeError:
                fn_args = {}

            logger.info("Dispatching tool: %s | args: %s", fn_name, fn_args)
            tool_result = _dispatch_tool(fn_name, fn_args, context)

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_result,
                }
            )

    # ── Build final response ─────────────────────────────────────────────────
    signals = context.get("signals", {})
    account_brief = context.get("account_brief", "")
    email_result = context.get("email_result", {})

    return {
        "signals": signals,
        "account_brief": account_brief,
        "email_sent": email_result.get("status") == "sent",
        "email_subject": email_result.get("email_subject", ""),
        "email_body": email_result.get("email_body", ""),
    }
