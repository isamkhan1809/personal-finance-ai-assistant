"""
Spending categorisation using claude-3-5-haiku-20241022.
Batches transactions (20 per call) and returns JSON with an added 'category' field.
"""

import json
import logging
import os
from typing import Optional

import anthropic

logger = logging.getLogger(__name__)

CATEGORIES = [
    "Housing",
    "Food & Groceries",
    "Transport",
    "Entertainment",
    "Utilities",
    "Healthcare",
    "Shopping",
    "Income",
    "Savings",
    "Other",
]

BATCH_SIZE = 20

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is not set")
        _client = anthropic.Anthropic(api_key=api_key)
    return _client


def _categorise_batch(transactions: list[dict]) -> list[dict]:
    """Send a batch of transactions to Claude and return them with 'category' added."""
    client = _get_client()

    # Build a compact representation for the prompt
    tx_list = []
    for i, tx in enumerate(transactions):
        tx_list.append(f'{i}: "{tx["description"]}" amount={tx["amount"]:.2f}')

    prompt = f"""You are a bank transaction categoriser.
Categorise each transaction below into EXACTLY one of these categories:
{', '.join(CATEGORIES)}

Rules:
- Salary, wages, freelance income → Income
- Rent, mortgage, home insurance → Housing
- Supermarkets, restaurants, cafes, food delivery → Food & Groceries
- Bus, train, tube, taxi, fuel, parking → Transport
- Streaming, cinema, games, music, gym → Entertainment
- Electricity, gas, water, internet, phone → Utilities
- Pharmacy, doctor, dentist, hospital → Healthcare
- Online shopping, retail stores → Shopping
- Savings accounts, ISA transfers → Savings
- Anything else → Other

Transactions:
{chr(10).join(tx_list)}

Respond with ONLY a valid JSON array of objects with keys "index" and "category".
Example: [{{"index": 0, "category": "Food & Groceries"}}, ...]"""

    message = client.messages.create(
        model="claude-3-5-haiku-20241022",
        max_tokens=1024,
        messages=[{"role": "user", "content": prompt}],
    )

    response_text = message.content[0].text.strip()

    # Extract JSON from the response (handle markdown code blocks)
    if "```" in response_text:
        response_text = response_text.split("```")[1]
        if response_text.startswith("json"):
            response_text = response_text[4:]

    try:
        results = json.loads(response_text)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse Claude response: %s\nResponse: %s", e, response_text)
        # Fall back: assign 'Other' to all
        results = [{"index": i, "category": "Other"} for i in range(len(transactions))]

    # Build index → category map
    category_map = {item["index"]: item.get("category", "Other") for item in results}

    # Augment transactions
    categorised = []
    for i, tx in enumerate(transactions):
        cat = category_map.get(i, "Other")
        # Validate category
        if cat not in CATEGORIES:
            cat = "Other"
        categorised.append({**tx, "category": cat})

    return categorised


def categorise_transactions(transactions: list[dict]) -> list[dict]:
    """
    Categorise all transactions, batching 20 at a time.
    Returns a new list with an added 'category' key on each dict.
    """
    if not transactions:
        return []

    all_categorised: list[dict] = []
    for start in range(0, len(transactions), BATCH_SIZE):
        batch = transactions[start : start + BATCH_SIZE]
        logger.info("Categorising batch %d–%d of %d", start, start + len(batch), len(transactions))
        categorised = _categorise_batch(batch)
        all_categorised.extend(categorised)

    return all_categorised


def aggregate_by_category(categorised: list[dict]) -> dict[str, float]:
    """
    Sum amounts by category.
    Returns dict mapping category name → total amount (positive = spent/received).
    """
    totals: dict[str, float] = {}
    for tx in categorised:
        cat = tx.get("category", "Other")
        totals[cat] = totals.get(cat, 0.0) + abs(tx["amount"])
    return totals
