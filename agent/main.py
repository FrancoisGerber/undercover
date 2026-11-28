"""The UnderCover Agent."""

import os
from typing import Any

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent import tools

load_dotenv(override=True)

DEFAULT_MODEL = "openai/gpt-6-luna"
DEFAULT_OPENROUTER_URL = "https://openrouter.ai/api/v1"
DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"


def model() -> BaseChatModel:
    """Return the model configured in .env."""
    name = os.getenv("MODEL_NAME") or os.getenv("MODEL") or DEFAULT_MODEL
    base_url = os.getenv("MODEL_BASE_URL") or os.getenv("OPENROUTER_BASE_URL")
    temperature = float(os.getenv("MODEL_TEMPERATURE", "0.2"))

    if os.getenv("MODEL_PROVIDER", "openrouter").lower() == "ollama":
        url = (base_url or DEFAULT_OLLAMA_URL).removesuffix("/v1").rstrip("/")
        return ChatOllama(
            model=name,
            base_url=url,
            num_ctx=int(os.getenv("MODEL_NUM_CTX", "16384")),
            reasoning=os.getenv("MODEL_REASONING", "false").lower() == "true",
            temperature=temperature,
        )

    key = os.getenv("OPENROUTER_API_KEY") or os.getenv("MODEL_API_KEY") or ""
    return ChatOpenAI(
        model=name,
        base_url=base_url or DEFAULT_OPENROUTER_URL,
        api_key=SecretStr(key),
        reasoning_effort=os.getenv("MODEL_REASONING_EFFORT", "low"),
        temperature=temperature,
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
