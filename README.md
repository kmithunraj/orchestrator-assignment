# Mini Agent Orchestrator

A lightweight, event-driven order processing agent built with `Python`, `FastAPI`, and async tools.

This version is upgraded to be more robust than a pure LLM-only planner:
- Hybrid planning (`LLM first`, deterministic fallback parser).
- Stronger guardrails (email blocked unless cancellation succeeds first).
- Better reliability when prompts are varied or imperfect.

## Architecture

The system has three clear layers:

1. **Planner**
   - Tries an LLM planner first (Gemini JSON output).
   - Falls back to deterministic parsing if the LLM fails, returns invalid JSON, or API key is missing.
   - Produces structured `Plan` with metadata: `source` (`llm` or `fallback`) and `user_intent`.

2. **Orchestrator**
   - Executes tasks sequentially and asynchronously.
   - Maintains execution logs for every task.
   - Enforces guardrails:
     - Unknown tools fail fast.
     - `send_email` is blocked until `cancel_order` succeeds.
     - Any tool failure short-circuits the remaining workflow.

3. **Tool Registry**
   - `cancel_order(order_id)` with 20% random failure simulation.
   - `send_email(email, message)` with async delay simulation.
   - Input validation for missing required arguments.

## Why this is safer

- **LLM unreliability handling:** strict Pydantic validation + deterministic fallback parsing.
- **Stateful execution safety:** explicit state (`cancellation_succeeded`) avoids accidental side effects.
- **Transparent output:** response includes detailed logs and `plan_source` for debugging.

## Setup

### Prerequisites
- Python 3.9+
- (Optional) `GEMINI_API_KEY` for LLM planning path

### Installation
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file if you want LLM planning:
```bash
GEMINI_API_KEY=your_key_here
```

Run the API:
```bash
python -m app.main
```

API: `http://127.0.0.1:8000`  
Docs: `http://127.0.0.1:8000/docs`

## API

`POST /process`

Request:
```json
{
  "prompt": "Cancel my order #9921 and email me at user@example.com"
}
```

Response fields:
- `status`: completed / failed / error
- `reason`: failure explanation when applicable
- `logs`: step-by-step execution trail
- `plan_source`: `llm` or `fallback`

## Working Prompt Examples

These now parse reliably with either LLM or fallback:

1. `Cancel order #9921 and email me at user@example.com`
2. `Please stop order 9921 and notify user@example.com`
3. `Abort my order #A-77 and send confirmation mail to ops@test.org`
4. `Void order #ZX-2048, email confirmation to admin@company.io`
5. `Cancel #10002 and send an update to me@example.net`

## Quick Test

```bash
curl -X POST "http://127.0.0.1:8000/process" \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Please stop order #9921 and notify user@example.com"}'
```

## Stress / Guardrail Check

Use:
```bash
python stress_test.py
```

Expected behavior:
- Around 20% cancellation failures.
- On those failures, email step is blocked by guardrails.
