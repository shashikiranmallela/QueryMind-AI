from langgraph.graph import StateGraph, START, END
from .state import AgentState
from .nodes import planner, generator, validator, executor, repair, analyst, visualizer
from ..database import registry
from ..retrieval import retrieve, retrieve_rules
import os
from pathlib import Path

def build_graph():
    graph = StateGraph(AgentState)
    for name, fn in [("planner", planner), ("generator", generator), ("validator", validator),
                     ("executor", executor), ("repair", repair), ("analyst", analyst),
                     ("visualizer", visualizer)]:
        graph.add_node(name, fn)
    graph.add_edge(START, "planner")
    graph.add_edge("planner", "generator")
    graph.add_edge("generator", "validator")

    def after_validation(state):
        if not state.get("error"):
            return "executor"
        return "repair" if state.get("attempts", 0) < 2 else "analyst"

    def after_execution(state):
        if not state.get("error"):
            return "analyst"
        return "repair" if state.get("attempts", 0) < 2 else "analyst"

    graph.add_conditional_edges("validator", after_validation,
        {"executor": "executor", "repair": "repair", "analyst": "analyst"})
    graph.add_conditional_edges("executor", after_execution,
        {"repair": "repair", "analyst": "analyst"})
    graph.add_edge("repair", "validator")
    graph.add_edge("analyst", "visualizer")
    graph.add_edge("visualizer", END)
    return graph.compile()

agent_graph = build_graph()

def run_agent(question, connection_id, history=""):
    item = registry.get(connection_id)
    dialect = "duckdb" if item["kind"] == "duckdb" else item["engine"].dialect.name
    previous = [l[6:] for l in history.splitlines() if l.startswith("User: ")][-1:]
    context, method = retrieve(registry.schema(connection_id), " ".join(previous + [question]),
                               registry.foreign_keys(connection_id))
    path = os.getenv("GLOSSARY_PATH") or Path(__file__).resolve().parents[2] / "glossary.md"
    rules = retrieve_rules(question, path)
    if rules:
        context += "\nBUSINESS RULES (follow these):\n" + "\n".join(rules)
    hints = registry.value_hints(connection_id)
    if hints:
        context += "\nACTUAL COLUMN VALUES:\n" + hints
    result = agent_graph.invoke({
        "question": question, "connection_id": connection_id,
        "relevant_schema": context,
        "history": history, "dialect": dialect, "attempts": 0, "trace": [f"Schema Agent: {method}, {len(rules)} business rules"], "error": ""
    })
    import pandas as pd
    df = result.get("dataframe")
    if df is None:
        df = pd.DataFrame()
    return {"answer": result.get("answer", ""), "sql": result.get("sql", ""),
            "dataframe": df, "chart": result.get("chart"), "insights": result.get("insights", []),
            "trace": result.get("trace", []), "attempts": result.get("attempts", 0)}
