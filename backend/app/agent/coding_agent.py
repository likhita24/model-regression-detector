"""
LangGraph ReAct coding agent.

Flow: generate code → run_code tool → observe output → fix if needed → repeat (max 5 turns)
"""
import re
from typing import Annotated, Any
import operator

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langchain_core.tools import tool
from langchain_anthropic import ChatAnthropic
from langchain_ollama import ChatOllama
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode
from typing_extensions import TypedDict

from app.agent.code_runner import run_code_against_tests
from app.models.schemas import AgentTurn, Problem, RunConfig

MAX_TURNS = 5


# ── State ─────────────────────────────────────────────────────────────────────

class AgentState(TypedDict):
    messages: Annotated[list, operator.add]
    problem: Problem
    turns: int
    agent_trace: list[AgentTurn]
    final_code: str | None
    done: bool


# ── Tool ──────────────────────────────────────────────────────────────────────

def make_run_code_tool(problem: Problem):
    @tool
    def run_code(code: str) -> str:
        """
        Execute Python code against the problem's test cases.
        Returns test results showing which cases passed or failed.
        Always call this to verify your solution before finishing.
        """
        passed, total, log = run_code_against_tests(code, problem)
        return f"Results: {passed}/{total} tests passed\n\n{log}"
    return run_code


# ── LLM factory ──────────────────────────────────────────────────────────────

def get_llm(config: RunConfig):
    if config.model_provider == "anthropic":
        return ChatAnthropic(model=config.model_id, temperature=0, max_tokens=2048)
    return ChatOllama(model=config.model_id, temperature=0)


# ── Nodes ─────────────────────────────────────────────────────────────────────

def build_agent_node(llm_with_tools):
    def agent_node(state: AgentState) -> dict:
        response = llm_with_tools.invoke(state["messages"])

        # Extract code from the last AI message or tool call args
        code = _extract_code(response)
        turn_num = state["turns"] + 1

        # Record trace entry (code will be populated after tool runs)
        trace_entry = AgentTurn(turn=turn_num, code=code)

        done = (
            turn_num >= MAX_TURNS
            or (isinstance(response, AIMessage) and not response.tool_calls)
        )

        return {
            "messages": [response],
            "turns": turn_num,
            "agent_trace": state["agent_trace"] + [trace_entry],
            "final_code": code or state.get("final_code"),
            "done": done,
        }
    return agent_node


def make_tool_node_with_trace(run_code_tool):
    base_tool_node = ToolNode([run_code_tool])

    def tool_node_with_trace(state: AgentState) -> dict:
        result = base_tool_node.invoke(state)
        messages = result.get("messages", [])

        # Update last trace entry with test results
        trace = list(state["agent_trace"])
        if trace and messages:
            last_tool_msg = next(
                (m for m in reversed(messages) if isinstance(m, ToolMessage)), None
            )
            if last_tool_msg:
                content = last_tool_msg.content
                passed, total = _parse_test_results(content)
                trace[-1] = AgentTurn(
                    turn=trace[-1].turn,
                    code=trace[-1].code,
                    stdout=content,
                    passed_tests=passed,
                    total_tests=total,
                )
                # Mark self-corrected if this isn't turn 1 and previous turn failed
                if len(trace) > 1 and trace[-2].passed_tests is not None:
                    prev_passed = trace[-2].passed_tests or 0
                    if prev_passed < (total or 0) and (passed or 0) > prev_passed:
                        pass  # tracked at eval time

        return {"messages": messages, "agent_trace": trace}
    return tool_node_with_trace


def should_continue(state: AgentState) -> str:
    if state.get("done"):
        return "end"
    last_msg = state["messages"][-1] if state["messages"] else None
    if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
        return "tools"
    return "end"


# ── Graph builder ─────────────────────────────────────────────────────────────

def build_graph(config: RunConfig, problem: Problem):
    run_code_tool = make_run_code_tool(problem)
    llm = get_llm(config)
    llm_with_tools = llm.bind_tools([run_code_tool])

    agent_node = build_agent_node(llm_with_tools)
    tool_node = make_tool_node_with_trace(run_code_tool)

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tool_node)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    graph.add_edge("tools", "agent")

    return graph.compile()


# ── Main entry ────────────────────────────────────────────────────────────────

async def run_coding_agent(config: RunConfig, problem: Problem) -> dict[str, Any]:
    """
    Run the coding agent on a single problem.
    Returns final_code, agent_trace, turns_taken.
    """
    graph = build_graph(config, problem)

    system_prompt = (
        "You are an expert Python programmer. Solve the given coding problem step by step.\n"
        "1. Write a clean Python solution.\n"
        "2. Always call the run_code tool to test your solution.\n"
        "3. If tests fail, read the error carefully and fix your code.\n"
        "4. Keep iterating until all tests pass or you've exhausted your attempts.\n"
        "Return only valid Python code — no markdown fences, no explanations outside code."
    )

    initial_prompt = (
        f"Problem: {problem.title}\n\n"
        f"{problem.description}\n\n"
        f"Function signature: {problem.function_signature}\n\n"
        "Write the solution and test it using the run_code tool."
    )

    initial_state: AgentState = {
        "messages": [
            HumanMessage(content=system_prompt),
            HumanMessage(content=initial_prompt),
        ],
        "problem": problem,
        "turns": 0,
        "agent_trace": [],
        "final_code": None,
        "done": False,
    }

    final_state = await graph.ainvoke(initial_state)

    return {
        "final_code": final_state.get("final_code"),
        "agent_trace": final_state.get("agent_trace", []),
        "turns_taken": final_state.get("turns", 0),
    }


# ── Helpers ───────────────────────────────────────────────────────────────────

def _extract_code(message: AIMessage) -> str | None:
    if message.tool_calls:
        for tc in message.tool_calls:
            if tc.get("name") == "run_code":
                return tc.get("args", {}).get("code")
    # Fallback: extract from message content
    content = message.content if isinstance(message.content, str) else ""
    match = re.search(r"```python\n(.*?)```", content, re.DOTALL)
    if match:
        return match.group(1).strip()
    return content.strip() or None


def _parse_test_results(content: str) -> tuple[int | None, int | None]:
    match = re.search(r"(\d+)/(\d+) tests passed", content)
    if match:
        return int(match.group(1)), int(match.group(2))
    return None, None
