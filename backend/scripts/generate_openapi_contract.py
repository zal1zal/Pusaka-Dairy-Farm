"""Regenerate contracts/openapi.yaml from the Pydantic AI schemas.

Run from the backend directory:

    python scripts/generate_openapi_contract.py
"""

import sys
from pathlib import Path
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
import yaml
from app.schemas.chat import ChatRequest, ChatResponse
from app.schemas.common import ErrorResponse
from app.schemas.intent import IntentPredictRequest, IntentPredictResponse
from app.schemas.report import (
    QuestionTrendsRequest, QuestionTrendsResponse,
    WeeklyReportRequest, WeeklyReportResponse,
)
from app.schemas.sentiment import (
    PriorityAlertsResponse, SentimentBatchRequest, SentimentBatchResponse,
    SentimentPredictRequest, SentimentPredictResponse, SentimentShowcaseResponse,
)

models = {
    "ChatRequest": ChatRequest, "ChatResponse": ChatResponse,
    "IntentPredictRequest": IntentPredictRequest,
    "IntentPredictResponse": IntentPredictResponse,
    "SentimentPredictRequest": SentimentPredictRequest,
    "SentimentPredictResponse": SentimentPredictResponse,
    "SentimentBatchRequest": SentimentBatchRequest,
    "SentimentBatchResponse": SentimentBatchResponse,
    "SentimentShowcaseResponse": SentimentShowcaseResponse,
    "PriorityAlertsResponse": PriorityAlertsResponse,
    "QuestionTrendsRequest": QuestionTrendsRequest,
    "QuestionTrendsResponse": QuestionTrendsResponse,
    "WeeklyReportRequest": WeeklyReportRequest,
    "WeeklyReportResponse": WeeklyReportResponse,
    "ErrorResponse": ErrorResponse,
}

components = {}
for name, model in models.items():
    schema = model.model_json_schema(ref_template="#/components/schemas/{model}")
    for def_name, def_schema in schema.pop("$defs", {}).items():
        components.setdefault(def_name, def_schema)
    schema.pop("title", None)
    components[name] = schema

def ref(name):
    return {"$ref": f"#/components/schemas/{name}"}

def body(name):
    return {"required": True, "content": {"application/json": {"schema": ref(name)}}}

def ok(name, description):
    return {"description": description,
            "content": {"application/json": {"schema": ref(name)}}}

def err(description):
    return {"description": description,
            "content": {"application/json": {"schema": ref("ErrorResponse")}}}

paths = {
    "/api/v1/chat": {"post": {
        "summary": "Consult the AI chatbot",
        "operationId": "chat",
        "tags": ["AI Chatbot"],
        "requestBody": body("ChatRequest"),
        "responses": {"200": ok("ChatResponse", "Chat reply or guardrail refusal"),
                      "422": err("Validation error"),
                      "429": err("LLM quota exceeded"),
                      "503": err("AI service unavailable")},
    }},
    "/api/v1/intent/predict": {"post": {
        "summary": "Classify consultation intent",
        "operationId": "predictIntent",
        "tags": ["AI Chatbot"],
        "requestBody": body("IntentPredictRequest"),
        "responses": {"200": ok("IntentPredictResponse", "Intent prediction"),
                      "422": err("Validation error"),
                      "503": err("Intent model unavailable")},
    }},
    "/api/v1/sentiment/predict": {"post": {
        "summary": "Classify one customer review",
        "operationId": "predictSentiment",
        "tags": ["Sentiment"],
        "requestBody": body("SentimentPredictRequest"),
        "responses": {"200": ok("SentimentPredictResponse", "Sentiment prediction"),
                      "422": err("Validation error"),
                      "503": err("Sentiment model unavailable")},
    }},
    "/api/v1/sentiment/batch": {"post": {
        "summary": "Classify a batch of customer reviews",
        "operationId": "predictSentimentBatch",
        "tags": ["Sentiment"],
        "requestBody": body("SentimentBatchRequest"),
        "responses": {"200": ok("SentimentBatchResponse", "Sentiment predictions"),
                      "422": err("Validation error"),
                      "503": err("Sentiment model unavailable")},
    }},
    "/api/v1/sentiment/showcase": {"get": {
        "summary": "List showcase testimonials",
        "operationId": "listSentimentShowcase",
        "tags": ["Sentiment"],
        "responses": {"200": ok("SentimentShowcaseResponse", "Showcase testimonials")},
    }},
    "/api/v1/sentiment/priority-alerts": {"get": {
        "summary": "List negative reviews needing follow-up",
        "operationId": "listPriorityAlerts",
        "tags": ["Sentiment"],
        "responses": {"200": ok("PriorityAlertsResponse", "Priority alerts")},
    }},
    "/api/v1/reports/question-trends": {"post": {
        "summary": "Summarize customer question trends",
        "operationId": "questionTrends",
        "tags": ["Reports"],
        "requestBody": body("QuestionTrendsRequest"),
        "responses": {"200": ok("QuestionTrendsResponse", "Question trend summary"),
                      "422": err("Validation error"),
                      "429": err("LLM quota exceeded"),
                      "503": err("Report service unavailable")},
    }},
    "/api/v1/reports/weekly-performance": {"post": {
        "summary": "Generate the weekly performance report",
        "operationId": "weeklyPerformanceReport",
        "tags": ["Reports"],
        "requestBody": body("WeeklyReportRequest"),
        "responses": {"200": ok("WeeklyReportResponse", "Weekly performance report"),
                      "422": err("Validation error"),
                      "429": err("LLM quota exceeded"),
                      "503": err("Report service unavailable")},
    }},
}

doc = {
    "openapi": "3.1.0",
    "info": {
        "title": "Pusaka Dairy Farm AI API",
        "version": "0.1.0",
        "description": (
            "Draft contract for the AI endpoints owned by the Gen AI team. "
            "Schemas mirror the Pydantic models in backend/app/schemas. "
            "Endpoint wiring lands in later phases; this contract is the "
            "shared reference for frontend and backend work."
        ),
    },
    "servers": [{"url": "http://localhost:8000", "description": "Local development"}],
    "paths": paths,
    "components": {"schemas": dict(sorted(components.items()))},
}

out = BACKEND_DIR.parent / "contracts" / "openapi.yaml"
with open(out, "w") as f:
    f.write("# Generated from the Pydantic schemas in backend/app/schemas.\n")
    f.write("# Regenerate instead of editing component schemas by hand.\n")
    yaml.safe_dump(doc, f, sort_keys=False, allow_unicode=True, width=100)
print("wrote", out, len(components), "component schemas")
