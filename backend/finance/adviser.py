"""
Personalised budget advice using claude-3-5-sonnet-20241022.
Produces a rich summary with 50/30/20 analysis, savings rate, and top 3 actions.
"""

import json
import logging
import os
from typing import Optional

import anthropic

logger = logging.getLogger(__name__)

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set")
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def generate_advice(summary: dict) -> dict:
    """
    Generate personalised budgeting advice.

    Expected `summary` keys:
      - total_income: float
      - total_spending: float
      - category_breakdown: dict {category: amount}

    Returns dict with:
      - total_income
      - total_spending
      - savings_rate  (%)
      - category_breakdown
      - advice  (markdown string)
      - 50_30_20_analysis  (dict)
      - top_3_actions  (list[str])
    """
    total_income = float(summary.get("total_income", 0))
    total_spending = float(summary.get("total_spending", 0))
    category_breakdown = summary.get("category_breakdown", {})

    # Remove Income from spending breakdown for advice purposes
    spending_breakdown = {
        k: v for k, v in category_breakdown.items() if k != "Income"
    }

    savings_amount = total_income - total_spending
    savings_rate = (savings_amount / total_income * 100) if total_income > 0 else 0.0

    # 50/30/20 rule
    needs_categories = {"Housing", "Food & Groceries", "Transport", "Utilities", "Healthcare"}
    wants_categories = {"Entertainment", "Shopping", "Other"}
    savings_categories = {"Savings"}

    actual_needs = sum(v for k, v in spending_breakdown.items() if k in needs_categories)
    actual_wants = sum(v for k, v in spending_breakdown.items() if k in wants_categories)
    actual_savings = savings_amount  # what's left after all spending

    ideal_needs = total_income * 0.50
    ideal_wants = total_income * 0.30
    ideal_savings = total_income * 0.20

    analysis_50_30_20 = {
        "needs": {
            "actual": round(actual_needs, 2),
            "ideal": round(ideal_needs, 2),
            "actual_pct": round(actual_needs / total_income * 100, 1) if total_income else 0,
            "ideal_pct": 50,
        },
        "wants": {
            "actual": round(actual_wants, 2),
            "ideal": round(ideal_wants, 2),
            "actual_pct": round(actual_wants / total_income * 100, 1) if total_income else 0,
            "ideal_pct": 30,
        },
        "savings": {
            "actual": round(actual_savings, 2),
            "ideal": round(ideal_savings, 2),
            "actual_pct": round(savings_rate, 1),
            "ideal_pct": 20,
        },
    }

    # Build prompt
    breakdown_text = "\n".join(
        f"  - {cat}: £{amt:.2f} ({amt/total_income*100:.1f}% of income)"
        for cat, amt in sorted(spending_breakdown.items(), key=lambda x: x[1], reverse=True)
    ) or "  No breakdown available."

    prompt = f"""You are a knowledgeable, friendly personal finance advisor.

Here is a client's monthly financial summary:
- Total Income: £{total_income:.2f}
- Total Spending: £{total_spending:.2f}
- Net Savings: £{savings_amount:.2f}
- Savings Rate: {savings_rate:.1f}%

Spending breakdown by category:
{breakdown_text}

50/30/20 Rule Analysis:
- Needs (Housing, Food, Transport, Utilities, Healthcare): £{actual_needs:.2f} ({actual_needs/total_income*100:.1f}%) vs ideal 50% (£{ideal_needs:.2f})
- Wants (Entertainment, Shopping, Other): £{actual_wants:.2f} ({actual_wants/total_income*100:.1f}%) vs ideal 30% (£{ideal_wants:.2f})
- Savings: £{actual_savings:.2f} ({savings_rate:.1f}%) vs ideal 20% (£{ideal_savings:.2f})

Please provide:
1. A personalised budgeting analysis (3-4 paragraphs in markdown). Be specific about their numbers, encouraging but honest.
2. Exactly 3 concrete, actionable steps they can take this month to improve their finances.

Respond with ONLY valid JSON in this exact structure:
{{
  "advice": "<markdown string with personalised analysis>",
  "top_3_actions": ["action 1", "action 2", "action 3"]
}}"""

    client = _get_client()
    message = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=2048,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text.strip()

    # Strip markdown code block if present
    if "```" in response_text:
        parts = response_text.split("```")
        for part in parts:
            part = part.strip()
            if part.startswith("json"):
                part = part[4:].strip()
            if part.startswith("{"):
                response_text = part
                break

    try:
        ai_output = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse adviser response: %s\nResponse: %s", e, response_text)
        ai_output = {
            "advice": "Unable to generate personalised advice at this time. Please try again.",
            "top_3_actions": [
                "Review your largest spending categories",
                "Set up automatic savings transfers",
                "Track daily expenses for one week",
            ],
        }

    return {
        "total_income": round(total_income, 2),
        "total_spending": round(total_spending, 2),
        "savings_rate": round(savings_rate, 2),
        "category_breakdown": {k: round(v, 2) for k, v in category_breakdown.items()},
        "advice": ai_output.get("advice", ""),
        "50_30_20_analysis": analysis_50_30_20,
        "top_3_actions": ai_output.get("top_3_actions", []),
    }
