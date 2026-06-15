"""
CSV and PDF bank statement parser.
Produces a normalised list of transaction dicts with keys:
  date, description, amount (float, negative = debit), type (debit|credit)
"""

import io
import re
import csv
import logging
from datetime import datetime
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# CSV parsing
# ---------------------------------------------------------------------------

def _parse_date(value: str) -> str:
    """Try several common date formats and return ISO-8601 string."""
    formats = [
        "%Y-%m-%d", "%d/%m/%Y", "%m/%d/%Y",
        "%d-%m-%Y", "%m-%d-%Y", "%d %b %Y",
        "%d/%m/%y", "%m/%d/%y",
    ]
    value = value.strip()
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    # Return as-is if we cannot parse
    return value


def parse_csv(file_content: bytes) -> list[dict]:
    """
    Parse a CSV bank statement.

    Accepted column sets (case-insensitive):
      • date, description, amount, type   (canonical)
      • date, description, debit, credit  (split-column)
      • date, narration/details, amount
      • date, description, amount         (no type – derive from sign)
    """
    text = file_content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    # Normalise header names to lower-case, strip whitespace
    raw_rows = list(reader)
    if not raw_rows:
        return []

    # Re-key with lowercase stripped names
    rows = [{k.strip().lower(): v.strip() for k, v in row.items()} for row in raw_rows]

    transactions: list[dict] = []
    for row in rows:
        # --- date ---
        date_val = (
            row.get("date") or row.get("transaction date") or
            row.get("value date") or ""
        )
        if not date_val:
            continue  # skip rows without a date

        # --- description ---
        description = (
            row.get("description") or row.get("narration") or
            row.get("details") or row.get("memo") or
            row.get("payee") or "Unknown"
        )

        # --- amount ---
        # Case 1: single 'amount' column
        if "amount" in row:
            try:
                amount = float(row["amount"].replace(",", "").replace(" ", ""))
            except (ValueError, AttributeError):
                continue
            # Derive type from sign if no type column
            if "type" in row and row["type"].strip():
                tx_type = row["type"].strip().lower()
                # Some statements say 'dr'/'cr'
                if tx_type in ("dr", "debit"):
                    tx_type = "debit"
                    if amount > 0:
                        amount = -amount
                elif tx_type in ("cr", "credit"):
                    tx_type = "credit"
                    if amount < 0:
                        amount = abs(amount)
                else:
                    tx_type = "credit" if amount >= 0 else "debit"
            else:
                tx_type = "credit" if amount >= 0 else "debit"

        # Case 2: separate debit/credit columns
        elif "debit" in row or "credit" in row:
            debit_str = row.get("debit", "").replace(",", "").strip()
            credit_str = row.get("credit", "").replace(",", "").strip()
            debit = float(debit_str) if debit_str else 0.0
            credit = float(credit_str) if credit_str else 0.0
            if credit > 0:
                amount = credit
                tx_type = "credit"
            else:
                amount = -abs(debit)
                tx_type = "debit"
        else:
            continue  # cannot determine amount

        transactions.append({
            "date": _parse_date(date_val),
            "description": description,
            "amount": amount,
            "type": tx_type,
        })

    return transactions


# ---------------------------------------------------------------------------
# PDF parsing
# ---------------------------------------------------------------------------

def parse_pdf(file_content: bytes) -> list[dict]:
    """
    Extract transactions from a PDF bank statement using pypdf.
    Looks for lines matching: <date>  <description>  <amount>
    """
    try:
        from pypdf import PdfReader
    except ImportError:
        raise RuntimeError("pypdf is required for PDF parsing. Install it with: pip install pypdf")

    reader = PdfReader(io.BytesIO(file_content))
    full_text = ""
    for page in reader.pages:
        full_text += page.extract_text() + "\n"

    transactions = _extract_transactions_from_text(full_text)
    return transactions


def _extract_transactions_from_text(text: str) -> list[dict]:
    """
    Regex-based extraction of transaction lines from raw PDF text.
    Tries several common statement layouts.
    """
    transactions: list[dict] = []

    # Pattern 1: DD/MM/YYYY  Description  -1,234.56 or 1,234.56
    pattern1 = re.compile(
        r"(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})\s+"  # date
        r"(.+?)\s+"                                    # description (non-greedy)
        r"([+-]?\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*$",  # amount at end of line
        re.MULTILINE,
    )

    # Pattern 2: YYYY-MM-DD Description Amount
    pattern2 = re.compile(
        r"(\d{4}-\d{2}-\d{2})\s+"
        r"(.+?)\s+"
        r"([+-]?\d{1,3}(?:,\d{3})*(?:\.\d{2})?)\s*$",
        re.MULTILINE,
    )

    for pattern in (pattern1, pattern2):
        for m in pattern.finditer(text):
            date_str, desc, amt_str = m.group(1), m.group(2).strip(), m.group(3)
            try:
                amount = float(amt_str.replace(",", ""))
            except ValueError:
                continue
            tx_type = "credit" if amount >= 0 else "debit"
            transactions.append({
                "date": _parse_date(date_str),
                "description": desc,
                "amount": amount,
                "type": tx_type,
            })
        if transactions:
            break  # found matches with this pattern, don't try next

    return transactions


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

def normalise_transactions(raw: list[dict]) -> pd.DataFrame:
    """
    Accept a list of raw transaction dicts and return a clean DataFrame with
    columns: date (str ISO-8601), description (str), amount (float), type (str).
    """
    if not raw:
        return pd.DataFrame(columns=["date", "description", "amount", "type"])

    df = pd.DataFrame(raw)

    # Ensure required columns exist
    for col in ("date", "description", "amount", "type"):
        if col not in df.columns:
            df[col] = None

    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    df["description"] = df["description"].fillna("Unknown").astype(str)
    df["type"] = df["type"].fillna("debit").astype(str)
    df["date"] = df["date"].fillna("").astype(str)

    # Drop rows with no useful data
    df = df[df["description"].str.strip() != ""]

    return df[["date", "description", "amount", "type"]].reset_index(drop=True)
