"""The UnderCover Agent."""

import os
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent import tools

load_dotenv(override=True)

OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
DEFAULT_MODEL = "openai/gpt-6-luna"


def model() -> ChatOpenAI:
    """Return the model named in MODEL_NAME, or GPT-6 Luna by default."""
    name = os.getenv("MODEL_NAME")
    key = os.getenv("OPENROUTER_API_KEY") or os.getenv("MODEL_API_KEY") or ""
    return ChatOpenAI(
        model=name or DEFAULT_MODEL,
        base_url=os.getenv("OPENROUTER_BASE_URL", OPENROUTER_BASE_URL),
        api_key=SecretStr(key),
        reasoning_effort=None if name else "low",
    )


def run(claim_id: str, thread_id: str, llm: BaseChatModel | None = None) -> str:
    """Work one claim and return the agent's explanation."""
    agent = create_agent(
        llm or model(),
        tools=tools.TOOLS,
        system_prompt=tools.fetch_instructions(),
    )
    token = tools.set_current_claim(claim_id)
    try:
        result: Any = agent.invoke(
            {"messages": [{"role": "user", "content": f"Work claim {claim_id}."}]},
            config={"configurable": {"thread_id": thread_id}},
        )
    finally:
        tools.reset_current_claim(token)
    return result["messages"][-1].text
