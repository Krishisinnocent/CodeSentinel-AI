from langgraph.graph import StateGraph, START, END
from . import nodes
from .state import ReviewState

ORDER = ["load_analysis", "retrieve_code", "code_quality", "security",
         "architecture", "testing", "lead_reviewer"]

def build_graph():
    builder = StateGraph(ReviewState)
    for name in ORDER:
        builder.add_node(name, getattr(nodes, name))
    for a, b in zip([START, *ORDER], [*ORDER, END]):
        builder.add_edge(a, b)
    return builder.compile()