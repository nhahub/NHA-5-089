import json
from src.ai.rag.llm import LLMService
from src.ai.assistant.tools import RECOMMENDATION_TOOLS


def extract_preferences(user_text: str) -> dict:
    """
    Extract telecom recommendation preferences from natural language.
    Uses the same LLM and tool schema as TelecomAssistant.
    """

    llm = LLMService()

    response = llm.client.chat.completions.create(
        model=llm.model,
        messages=[
            {
                "role": "system",
                "content": """
You extract telecom offer preferences from user messages.

Extract only preferences explicitly mentioned by the user.

Available service types:
- all
- mobile_data
- mobile_plans
- fixed_home
- home_wireless

Extract:
- budget: Maximum budget in Egyptian pounds.
- service_type: Requested telecom service type.
- min_quota: Minimum internet quota in GB.

Rules:
- Use null for unspecified budget or quota.
- Use "all" when service type is unspecified.
- Convert internet quota to GB when possible.
- Do not invent missing preferences.
- Return the extracted preferences using the provided function.
"""
            },
            {
                "role": "user",
                "content": user_text
            }
        ],
        tools=RECOMMENDATION_TOOLS[:1],
        tool_choice={
            "type": "function",
            "function": {"name": "recommend_offers"}
        },
        temperature=0,
        max_tokens=300
    )

    tool_call = response.choices[0].message.tool_calls[0]
    preferences = json.loads(tool_call.function.arguments)

    return {
        "budget": preferences.get("budget"),
        "service_type": preferences.get("service_type", "all"),
        "min_quota": preferences.get("min_quota") or 0
    }