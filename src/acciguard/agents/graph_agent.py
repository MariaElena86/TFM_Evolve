from __future__ import annotations

from typing import TypedDict

from acciguard.agents.rag_pipeline import retrieve_documents


class AgentState(TypedDict):
    question: str
    documents: list[str]
    context: list[str]
    answer: str


def build_agent():
    from langgraph.graph import END, StateGraph

    def retrieve(state: AgentState) -> AgentState:
        return {
            **state,
            "context": retrieve_documents(state["question"], state["documents"]),
        }

    def respond(state: AgentState) -> AgentState:
        if not state["context"]:
            answer = "No se encontró documentación de referencia para responder."
        else:
            answer = "Fuentes recuperadas: " + " | ".join(state["context"])
        return {**state, "answer": answer}

    graph = StateGraph(AgentState)
    graph.add_node("retrieve", retrieve)
    graph.add_node("respond", respond)
    graph.set_entry_point("retrieve")
    graph.add_edge("retrieve", "respond")
    graph.add_edge("respond", END)
    return graph.compile()
