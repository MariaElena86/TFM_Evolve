from acciguard.agents.rag_pipeline import retrieve_documents


def test_retrieval_returns_matching_documents():
    result = retrieve_documents("nieve burgos", ["Nieve en Burgos", "Tramo con lluvia"])
    assert result[0] == "Nieve en Burgos"
