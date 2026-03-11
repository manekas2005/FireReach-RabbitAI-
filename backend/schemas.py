from pydantic import BaseModel, EmailStr
from typing import Optional


class FireReachRequest(BaseModel):
    icp: str
    company: str
    email: str


class SignalsOutput(BaseModel):
    funding_rounds: str = ""
    leadership_changes: str = ""
    hiring_trends: str = ""
    website_activity: str = ""
    g2_category_trends: str = ""
    competitor_tool_churn: str = ""
    keyword_search_intent: str = ""
    social_mentions: str = ""
    tech_stack_changes: str = ""
    product_usage_signals: str = ""


class FireReachResponse(BaseModel):
    signals: dict
    account_brief: str
    email_sent: bool
    email_subject: str
    email_body: str
    error: Optional[str] = None
