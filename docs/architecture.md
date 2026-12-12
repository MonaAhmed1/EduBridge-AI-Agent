# EduBridge AI Architecture

## System architecture

```mermaid
flowchart LR
    Student[Student] --> UI[Streamlit UI<br/>app.py]
    UI --> Library[Document Library]
    Library --> Loader[Document loader<br/>PDF / DOCX / TXT]
    Loader --> Chunker[Cleaning and overlapping chunks]
    Chunker --> Embed[Sentence Transformers<br/>local embeddings]
    Embed --> Chroma[(ChromaDB<br/>persistent vectors + metadata)]
    UI --> RAG[RAG engine<br/>retrieve and filter]
    Chroma --> RAG
    RAG --> Gemini[Gemini client<br/>google-genai]
    Gemini <--> API[Gemini API]
    Gemini --> UI
    Gemini --> Tools[Validated local tools]
    Tools --> Calculator[Safe AST calculator]
    Tools --> Evaluator[Python quiz evaluator]
    UI --> Quiz[Quiz generation and grading]
    Quiz --> RAG
    Quiz --> Gemini
    UI --> StudyPath[Smart Study Path]
    StudyPath --> RAG
    StudyPath --> Gemini
```

## RAG workflow

```mermaid
sequenceDiagram
    actor Student
    participant UI as Streamlit UI
    participant RAG as RAGEngine
    participant Loader as Document loader
    participant Embed as LocalEmbedder
    participant DB as ChromaDB
    participant Gemini as GeminiTutor

    Student->>UI: Upload document
    UI->>RAG: index_document(filename, bytes)
    RAG->>Loader: extract pages and split chunks
    Loader-->>RAG: text chunks + page metadata
    RAG->>Embed: embed(chunk texts)
    Embed-->>RAG: normalized vectors
    RAG->>DB: persist vectors, text, source, hash, page
    DB-->>UI: indexed status

    Student->>UI: Ask question
    UI->>RAG: retrieve(question)
    RAG->>Embed: embed(question)
    Embed-->>RAG: query vector
    RAG->>DB: cosine similarity search
    DB-->>RAG: ranked chunks and metadata
    RAG-->>UI: relevant chunks
    UI->>Gemini: question + bounded history + excerpts
    Gemini-->>UI: grounded response
    UI-->>Student: answer + document/page references
```

## Tool-calling workflow

```mermaid
sequenceDiagram
    actor Student
    participant UI as Tool Calling Demo
    participant Gemini as Gemini API (AUTO function calling)
    participant Client as GeminiTutor
    participant Validate as Argument validation
    participant Tool as Calculator / quiz evaluator

    Student->>UI: Natural-language request
    UI->>Client: run_tool_calling(request)
    Client->>Gemini: request + function declarations
    Gemini-->>Client: function call (or normal text)
    loop At most 3 tool execution rounds
        Client->>Validate: validate tool name and arguments
        Validate->>Tool: execute valid arguments
        Tool-->>Client: deterministic result or validation error
        Client->>Gemini: function result
        Gemini-->>Client: follow-up or another function call
    end
    Client-->>UI: final response + actual tool results
    UI-->>Student: tool names, results, Gemini response
```
