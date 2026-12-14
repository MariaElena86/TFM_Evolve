def retrieve_documents(query: str, documents: list[str], limit: int = 4) -> list[str]:
    tokens = set(query.casefold().split())
    ranked = [
        (len(tokens.intersection(document.casefold().split())), document)
        for document in documents
    ]
    return [document for _, document in sorted(ranked, reverse=True)[:limit]]
