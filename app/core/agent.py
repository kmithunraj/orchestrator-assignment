import os
import re
import asyncio
from app.schema import Plan
from typing import Optional

try:
    import google.genai as genai
except ModuleNotFoundError:
    genai = None

class Planner:
    def __init__(self):
        api_key = os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key) if (genai and api_key) else None
        self.model = "gemini-2.5-flash"

    async def create_plan(self, user_prompt: str) -> Plan:
        llm_error = None
        if self.client:
            try:
                return await self._create_plan_with_llm(user_prompt)
            except Exception as exc:
                llm_error = str(exc)

        fallback_plan = self._create_plan_with_fallback(user_prompt)
        if llm_error:
            # Retain the reason for local debugging while still serving a plan.
            fallback_plan.user_intent = f"{fallback_plan.user_intent} (llm_fallback_reason: {llm_error})"
        return fallback_plan

    async def _create_plan_with_llm(self, user_prompt: str) -> Plan:
        prompt = f"""
You are a strict task planner for an order support agent.
Available tools:
1) cancel_order(order_id: str)
2) send_email(email: str, message: str)

Rules:
- Return ONLY JSON.
- Include keys: source, user_intent, tasks.
- source must be "llm".
- tasks must be an ordered list.
- Use only available tool names.
- If user asks to cancel order and send confirmation, plan cancel_order first then send_email.
- Never include unknown tools.

User request:
{user_prompt}

Expected JSON shape:
{{
  "source": "llm",
  "user_intent": "brief intent",
  "tasks": [
    {{
      "tool_name": "cancel_order",
      "arguments": {{"order_id": "9921"}},
      "description": "Cancel order 9921"
    }},
    {{
      "tool_name": "send_email",
      "arguments": {{"email": "user@example.com", "message": "Order 9921 cancellation confirmed."}},
      "description": "Email confirmation to user@example.com"
    }}
  ]
}}
""".strip()
        response = await asyncio.to_thread(
            self.client.models.generate_content,
            model=self.model,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        return Plan.model_validate_json(response.text)

    def _create_plan_with_fallback(self, user_prompt: str) -> Plan:
        prompt_lower = user_prompt.lower()
        order_match = re.search(
            r"(?:order\s*#?\s*|#)((?=[a-zA-Z0-9\-]*\d)[a-zA-Z0-9\-]+)",
            user_prompt,
            flags=re.IGNORECASE,
        )
        email_match = re.search(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b", user_prompt)

        cancel_intent_tokens = ("cancel", "stop", "abort", "void")
        should_cancel = any(token in prompt_lower for token in cancel_intent_tokens)
        should_email = any(token in prompt_lower for token in ("email", "mail", "notify", "notification"))

        tasks = []
        if should_cancel and order_match:
            order_id = order_match.group(1)
            tasks.append(
                {
                    "tool_name": "cancel_order",
                    "arguments": {"order_id": order_id},
                    "description": f"Cancel order {order_id}",
                }
            )

        if should_email and email_match:
            recipient = email_match.group(0)
            order_hint = order_match.group(1) if order_match else "your order"
            tasks.append(
                {
                    "tool_name": "send_email",
                    "arguments": {
                        "email": recipient,
                        "message": f"Your request for order {order_hint} has been processed.",
                    },
                    "description": f"Send update email to {recipient}",
                }
            )

        if not tasks:
            return Plan(
                source="fallback",
                user_intent="Could not confidently parse actionable steps from prompt",
                tasks=[],
            )

        return Plan(
            source="fallback",
            user_intent="Parsed from deterministic fallback planner",
            tasks=tasks,
        )