import sys

from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from agent import __main__ as cli
from agent import main, tools


class StubModel(GenericFakeChatModel):
    """A chat model that gives scripted replies in place of a real model."""

    def bind_tools(self, tools, **kwargs):
        return self


def call(name: str, args: dict, call_id: str) -> AIMessage:
    return AIMessage(
        content="", tool_calls=[{"name": name, "args": args, "id": call_id}]
    )


def decide_calls(payout: float) -> list[AIMessage]:
    return [
        call("start_claim", {"claim_id": "CLM-1001"}, "1"),
        call("get_claim", {"claim_id": "CLM-1001"}, "2"),
        call(
            "record_decision",
            {
                "claim_id": "CLM-1001",
                "outcome": "approve",
                "payout": payout,
                "explanation": "The delay was covered and the receipts are complete.",
                "policy_section": "Section 3: Trip Delay",
            },
            "3",
        ),
        call("pay_claim", {"claim_id": "CLM-1001", "amount": payout}, "4"),
    ]


def test_run_works_a_claim(client):
    replies = [*decide_calls(420.0), AIMessage(content="The delay was covered.")]
    explanation = main.run("CLM-1001", "thread-1", StubModel(messages=iter(replies)))
    assert explanation == "The delay was covered."
    detail = client.get("/api/claims/CLM-1001").json()
    assert detail["claim"]["status"] == "decided"
    assert detail["decision"]["outcome"] == "approve"
    assert detail["decision"]["payout"] == 420.0
    steps = [
        step["message"] for step in client.get("/api/claims/CLM-1001/activity").json()
    ]
    assert steps[0] == "Starting the claim"
    assert "Reading the claim" in steps
    assert "Paying $420.00" in steps


def test_run_stops_at_the_approval_limit(client):
    replies = [
        *decide_calls(1500.0),
        AIMessage(content="Approved. The payment waits for a handler."),
    ]
    explanation = main.run("CLM-1001", "thread-2", StubModel(messages=iter(replies)))
    assert explanation == "Approved. The payment waits for a handler."
    detail = client.get("/api/claims/CLM-1001").json()
    assert detail["claim"]["status"] == "awaiting_sign_off"
    assert detail["decision"]["paid_at"] is None


def test_run_uses_the_served_instructions(client, monkeypatch):
    seen = {}

    class FakeAgent:
        def invoke(self, *args, **kwargs):
            return {"messages": [AIMessage(content="done")]}

    def fake_create_agent(llm, tools, system_prompt):
        seen["system_prompt"] = system_prompt
        return FakeAgent()

    instructions = client.get("/api/agent/instructions").json()["text"]
    monkeypatch.setattr(main, "create_agent", fake_create_agent)
    assert main.run("CLM-1001", "thread-3", StubModel(messages=iter([]))) == "done"
    assert seen["system_prompt"] == instructions


def test_openrouter_model(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openrouter")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-6-luna")
    monkeypatch.setenv("MODEL_BASE_URL", "https://openrouter.ai/api/v1")
    monkeypatch.setenv("MODEL_TEMPERATURE", "0.2")
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-key")
    monkeypatch.delenv("MODEL_REASONING_EFFORT", raising=False)
    configured = main.model()
    assert isinstance(configured, ChatOpenAI)
    assert configured.model_name == "openai/gpt-6-luna"
    assert configured.reasoning_effort == "low"
    assert configured.temperature == 0.2


def test_openrouter_key_falls_back_to_model_api_key(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "openrouter")
    monkeypatch.setenv("MODEL_NAME", "openai/gpt-6-luna")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("MODEL_API_KEY", "local-key")
    configured = main.model()
    assert isinstance(configured, ChatOpenAI)
    key = configured.openai_api_key
    assert isinstance(key, SecretStr)
    assert key.get_secret_value() == "local-key"


def test_ollama_model_reads_the_environment(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "ollama")
    monkeypatch.setenv("MODEL_NAME", "qwen3.5:4b")
    monkeypatch.setenv("MODEL_BASE_URL", "http://127.0.0.1:11434/v1")
    monkeypatch.setenv("MODEL_NUM_CTX", "16384")
    monkeypatch.setenv("MODEL_REASONING", "false")
    monkeypatch.setenv("MODEL_TEMPERATURE", "0.2")
    configured = main.model()
    assert isinstance(configured, ChatOllama)
    assert configured.model == "qwen3.5:4b"
    assert configured.num_ctx == 16384
    assert configured.reasoning is False
    assert str(configured.base_url).startswith("http://127.0.0.1:11434")


def test_model_falls_back_to_the_lab_model(monkeypatch):
    monkeypatch.setenv("MODEL_PROVIDER", "ollama")
    monkeypatch.delenv("MODEL_NAME", raising=False)
    monkeypatch.setenv("MODEL", "bonsai-2:9b")
    configured = main.model()
    assert isinstance(configured, ChatOllama)
    assert configured.model == "bonsai-2:9b"


def test_command_line_runs_waiting_claims_in_order(client, monkeypatch, capsys):
    claims = [
        {"claim_id": "CLM-1001", "status": "waiting"},
        {"claim_id": "CLM-1002", "status": "in_progress"},
        {"claim_id": "CLM-1003", "status": "waiting"},
    ]
    worked = []
    monkeypatch.setattr(sys, "argv", ["agent"])
    monkeypatch.setattr(tools, "fetch_claims", lambda: claims)
    monkeypatch.setattr(
        cli, "run", lambda claim_id, thread_id: worked.append(claim_id) or "Reason."
    )
    monkeypatch.setattr(
        tools,
        "fetch_claim",
        lambda claim_id: {"decision": {"outcome": "approve", "payout": 420.0}},
    )
    cli.main()
    assert worked == ["CLM-1001", "CLM-1003"]
    output = capsys.readouterr().out
    assert "Working CLM-1001..." in output
    assert "CLM-1001: approve $420.00. Reason." in output


def test_command_line_works_one_claim(client, monkeypatch, capsys):
    worked = []
    monkeypatch.setattr(sys, "argv", ["agent", "CLM-1002"])
    monkeypatch.setattr(
        cli, "run", lambda claim_id, thread_id: worked.append(claim_id) or "Reason."
    )
    monkeypatch.setattr(
        tools,
        "fetch_claim",
        lambda claim_id: {"decision": {"outcome": "refer", "payout": 0.0}},
    )
    cli.main()
    assert worked == ["CLM-1002"]
    assert "CLM-1002: refer $0.00. Reason." in capsys.readouterr().out


def test_command_line_with_nothing_waiting(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["agent"])
    monkeypatch.setattr(
        tools, "fetch_claims", lambda: [{"claim_id": "CLM-1001", "status": "decided"}]
    )
    cli.main()
    assert capsys.readouterr().out.strip() == "No claims are waiting."


def test_command_line_describes_a_claim_without_a_decision(client):
    assert cli.describe("CLM-1001") == "CLM-1001: no decision $0.00"
