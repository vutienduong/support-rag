### Side project

Build **Internal Support Copilot**

Input:

```
support tickets
incident reports
runbooks
wiki docs
```

Pipeline:

```
ETL → embeddings → vector DB → RAG
```

User query:

```
"Why backup job fails on Windows Server 2019?"
```

System:

```
retrieve incidents
retrieve runbook
LLM synthesize answer
```

Tech stack:

```
Python
FastAPI
Qdrant / Weaviate
OpenAI embeddings
```

Bonus:

add

```
feedback loop → improve knowledge base
```

---
Architecture:

```
documents
   ↓
chunking
   ↓
embeddings
   ↓
vector DB
   ↓
RAG
   ↓
LLM answer
```

Dataset:

```
sample incident reports
support tickets
runbooks
docs
```

Features:

```
question answering
citations
feedback loop
```

Add evaluation:

```
groundedness
retrieval accuracy
hallucination rate
```

Demo:

```
query: "backup failure Windows Server"
```

Deliverables:

```
GitHub repo
architecture diagram
demo video
```
---

## Architecture Diagram

```
               +----------------+
               |  Documents     |
               +----------------+
                        |
                        v
                +---------------+
                | Chunking      |
                +---------------+
                        |
                        v
                +---------------+
                | Embeddings    |
                +---------------+
                        |
                        v
                 +-------------+
                 | Vector DB   |
                 +-------------+
                        |
                        v
User Query → Retriever → LLM → Answer
                        |
                        v
                  Feedback loop
```