from typing import TypedDict, List
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from agents import SummarizerAgents

# --- 1. LANGGRAPH STATE DEFINITION ---
class AgentState(TypedDict):
    source_text: str
    blueprint: str
    summary: str
    critique_notes: str
    iteration_count: int
    url: str
    recommendations: List[str]

# --- 2. CONDITIONAL ROUTING LOGIC ---
def should_continue(state: AgentState):
    """Evaluates if the summary passes QA or hit iteration ceilings."""
    if "APPROVED" in state.get("critique_notes", "") or state.get("iteration_count", 0) >= 2:
        return "recommender"
    return "writer"

# --- 3. GRAPH COMPILATION ---
def build_graph(agents: SummarizerAgents):
    workflow = StateGraph(AgentState)

    workflow.add_node("analyst", agents.analyst_node)
    workflow.add_node("writer", agents.writer_node)
    workflow.add_node("critiquer", agents.critiquer_node)
    workflow.add_node("recommender", agents.recommender_node)

    workflow.add_edge(START, "analyst")
    workflow.add_edge("analyst", "writer")
    workflow.add_edge("writer", "critiquer")

    workflow.add_conditional_edges(
        "critiquer",
        should_continue,
        {"recommender": "recommender", "writer": "writer"}
    )
    workflow.add_edge("recommender", END)

    memory = MemorySaver()
    return workflow.compile(checkpointer=memory)


# Instantiate default compiled graph instance
agents_instance = SummarizerAgents()
graph = build_graph(agents_instance)

