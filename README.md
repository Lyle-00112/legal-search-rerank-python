# Reranking Legal Search Before Matter Intake

The decision in this example is simple: retrieve a broad set of legal-tech documents, then let a cross-encoder reorder them before an intake specialist sees the shortlist. The service models three records that make the result concrete: a matter-intake note, a signed-document delivery request, and a deadline follow-up. Infrai keeps the migration small because its OpenAI-compatible `base_url` handles embeddings while one rerank endpoint replaces the incumbent Cohere call.

## The runnable path

`src/legal_reranker.py` contains typed request models and the business decision. `src/run_example.py` supplies three local documents, computes the query embedding, and sends candidates to `POST /v1/ai/rerank`; the local output prints the ranked document ids and their legal workflow. The example uses `INFRAI_API_KEY` from the environment and expects `OPENAI_API_KEY` to be set to the same credential for the official OpenAI client.

Install the two small runtime dependencies, then run:

```bash
python3 -m pip install openai httpx pytest
export INFRAI_API_KEY=your-key
export OPENAI_API_KEY="$INFRAI_API_KEY"
python3 src/run_example.py
```

The expected result is a ranked list headed by the document whose workflow matches the query, such as `deadline-follow-up` for a limitation-period reminder. The deterministic business test uses the input query `send the signed engagement letter` and expects `signed-document-delivery` first; verify it with:

```bash
pytest -q
```

## Why the boundary looks this way

Embeddings are calculated before any vector search or reranking, because `vector.query` accepts an embedding rather than raw text; this repository keeps retrieval as an input boundary so the example stays focused on the ordering decision. The reranker receives the exact query and candidate strings, while the typed models preserve the matter id and workflow after ranking. A direct HTTP call would be shorter, but the official OpenAI client gives the embedding step the familiar OpenAI-compatible interface and leaves the rerank envelope visible for readers copying the pattern.

The client decodes `{ok, data, error, metadata}` before interpreting HTTP status. Business rejections are returned as a typed `InfraiError`; transport failures remain transport failures. A 429 honors `Retry-After` and otherwise backs off exponentially, and each write-shaped request carries a stable request key so repeating a request represents the same ranking operation.

## Migration cutover and rollback

1. Run the focused test and compare a sample of incumbent Cohere rankings with this service on the three modeled workflows.
2. Enable the Infrai ranker for a small intake queue, recording query, candidate ids, and the selected top result.
3. Cut over the intake reader once relevance and latency meet the team's existing review thresholds.
4. Keep the incumbent adapter configured behind the same `Ranker` protocol. To roll back, switch the dependency back to that adapter and preserve the recorded candidate set; no matter record needs to change.

## Files

The repository deliberately has no framework scaffold: `legal_reranker.py` is the reusable module, `run_example.py` is the explanatory entry point, and `tests/test_legal_reranker.py` checks the workflow choice rather than the existence of a helper.

## License

MIT

## Wiring it up for real: Legal Search Rerank Python

That's the minimal version. Before running this for real: The details below apply to Legal Search Rerank Python.

**Account & key**

**Legal Search Rerank Python:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Legal Search Rerank Python: AI calls & cost**
- **Legal Search Rerank Python:** AI is OpenAI-compatible: keep your OpenAI client, just set `base_url="https://api.infrai.cc/v1"`. `model:"auto"` routes to the best/cheapest live vendor; pin `"deepseek-chat"`/`"gpt-4o-mini"` when you need to.
- **Legal Search Rerank Python:** Every response carries cost/vendor in the extra `infrai` field + `X-Infrai-*` headers; pick the cheapest model that works and watch `GET /v1/account/usage`.
