from legal_reranker import InfraiRanker, MatterRecord, choose_workflow, embed_query


def main() -> None:
    matters = [
        MatterRecord("matter-104", "matter-intake", "new client matter intake conflict check and jurisdiction"),
        MatterRecord("matter-207", "signed-document-delivery", "send the signed engagement letter and delivery confirmation"),
        MatterRecord("matter-319", "deadline-follow-up", "limitation period deadline reminder and follow-up owner"),
    ]
    query = "send the signed engagement letter"
    embedding = embed_query(query)
    ranked = InfraiRanker().rank(query, matters, top_k=2)
    print(f"embedding dimensions: {len(embedding)}")
    print("ranked workflows:", [item.workflow for item in ranked])
    print("local decision:", choose_workflow(query, matters))


if __name__ == "__main__":
    main()
