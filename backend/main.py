"""
Personal Finance AI Assistant — FastAPI Backend
"""

import logging
import os
from contextlib import asynccontextmanager
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from finance.adviser import generate_advice
from finance.categoriser import aggregate_by_category, categorise_transactions
from finance.parser import normalise_transactions, parse_csv, parse_pdf

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s — %(message)s")
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Pydantic models
# ---------------------------------------------------------------------------

class Transaction(BaseModel):
    date: str
    description: str
    amount: float
    type: str
    category: str | None = None


class AnalyseRequest(BaseModel):
    transactions: list[Transaction]


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Personal Finance AI Assistant starting up…")
    yield
    logger.info("Shutting down.")


app = FastAPI(
    title="Personal Finance AI Assistant",
    description="Upload bank statements and get AI-powered spending insights.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "personal-finance-ai-assistant"}


@app.post("/upload")
async def upload_statement(file: UploadFile = File(...)) -> dict[str, Any]:
    """
    Accept a CSV or PDF bank statement.
    Returns parsed transactions, category breakdown, and a full analysis summary.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")

    filename = file.filename.lower()
    content = await file.read()

    # --- Parse ---
    try:
        if filename.endswith(".csv"):
            raw = parse_csv(content)
        elif filename.endswith(".pdf"):
            raw = parse_pdf(content)
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type '{file.filename}'. Please upload a CSV or PDF.",
            )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Error parsing file")
        raise HTTPException(status_code=422, detail=f"Failed to parse file: {e}")

    if not raw:
        raise HTTPException(
            status_code=422,
            detail="No transactions found in the uploaded file. Please check the format.",
        )

    df = normalise_transactions(raw)
    transactions = df.to_dict(orient="records")

    # --- Categorise ---
    try:
        categorised = categorise_transactions(transactions)
    except Exception as e:
        logger.exception("Error categorising transactions")
        raise HTTPException(status_code=500, detail=f"Categorisation failed: {e}")

    # --- Aggregate ---
    category_totals = aggregate_by_category(categorised)

    total_income = sum(
        abs(tx["amount"]) for tx in categorised if tx.get("category") == "Income"
    )
    total_spending = sum(
        abs(tx["amount"]) for tx in categorised if tx.get("category") != "Income"
    )

    summary = {
        "total_income": round(total_income, 2),
        "total_spending": round(total_spending, 2),
        "num_transactions": len(categorised),
        "category_breakdown": {k: round(v, 2) for k, v in category_totals.items()},
    }

    return {
        "transactions": categorised,
        "summary": summary,
        "categories": category_totals,
    }


@app.post("/analyse")
async def analyse_transactions(body: AnalyseRequest) -> dict[str, Any]:
    """
    Accept a list of (already categorised) transactions and return full advice.
    """
    transactions = [tx.model_dump() for tx in body.transactions]

    if not transactions:
        raise HTTPException(status_code=400, detail="No transactions provided")

    # Recalculate totals from the provided data
    total_income = sum(
        abs(tx["amount"]) for tx in transactions if tx.get("category") == "Income"
    )
    total_spending = sum(
        abs(tx["amount"]) for tx in transactions if tx.get("category") != "Income"
    )
    category_breakdown = aggregate_by_category(transactions)

    summary_for_advice = {
        "total_income": total_income,
        "total_spending": total_spending,
        "category_breakdown": category_breakdown,
    }

    try:
        advice = generate_advice(summary_for_advice)
    except Exception as e:
        logger.exception("Error generating advice")
        raise HTTPException(status_code=500, detail=f"Advice generation failed: {e}")

    return advice
