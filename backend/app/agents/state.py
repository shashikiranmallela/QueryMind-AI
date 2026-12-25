from typing import TypedDict, Any

class AgentState(TypedDict, total=False):
    question: str
    connection_id: str
    relevant_schema: str
    history: str
    plan: str
    sql: str
    error: str
    attempts: int
    dataframe: Any
    answer: str
    insights: list[str]
    chart: dict
    trace: list[str]
    dialect: str
