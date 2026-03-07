# Internal Support Copilot Architecture

```mermaid
flowchart TD
    A[Documents: tickets incidents runbooks wiki] --> B[Chunking]
    B --> C[Embeddings: OpenAI]
    C --> D[Vector DB: Qdrant]
    D --> E[Retriever]
    U[User Query] --> E
    E --> F[LLM Synthesis]
    F --> G[Answer with Citations]
    G --> H[Feedback Loop]
    H --> B
```

## Pipeline

ETL -> embeddings -> vector DB -> RAG -> answer -> feedback loop.
