# Project Samarth

An intelligent Q&A system for Indian agricultural and climate data using a 3-Agent Architecture. This project aims to provide comprehensive and accurate answers to user queries by leveraging a sophisticated multi-agent system built with LangGraph, hybrid RAG, and a learning mechanism.

## 🎯 Project Status

The core 3-Agent system (Query Planner, Data Retrieval, Synthesis & Response) is complete and operational. A React-based frontend is also integrated.

## 📁 Project Structure

```
project-samarth/
├── data/
│   └── metadata/              # Enhanced JSON metadata files
├── agents/
│   ├── __init__.py
│   ├── state.py              # State definition for LangGraph
│   ├── agent1_query_planner.py    # Agent 1: Query decomposition + RAG
│   ├── agent2_data_retrieval.py   # Agent 2: API calls + learning
│   ├── agent3_synthesis.py        # Agent 3: Analysis + response
│   ├── orchestrator.py       # LangGraph workflow orchestrator ⭐
│   └── workflow.py           # Convenience wrapper
├── utils/
│   ├── __init__.py
│   ├── rag_tool.py           # Hybrid RAG (Vector + BM25)
│   ├── session_memory.py     # In-memory session storage
│   ├── api_client.py         # data.gov.in API client
│   ├── analysis_tools.py     # Data analysis tools (max, min, avg, etc.)
│   └── logger.py             # Logging utility
├── scripts/
│   ├── bootstrap.py          # Metadata enhancement script
│   ├── build_vector_index.py # Vector index builder
│   ├── collect_metadata.py   # Data collection scripts
│   ├── collect_samples.py
│   ├── collect_unique_values_paginated.py
│   ├── debug_full_workflow.py# Debugging script
│   └── diagnose_api_issue.py # Debugging script
├── tests/
│   ├── __init__.py
│   └── test_workflow.py      # Workflow tests
├── agent-chat-ui/            # React-based frontend
│   ├── public/
│   └── src/
├── api.py                    # FastAPI application entry point
├── main.py                   # Main application entry point (e.g., for Streamlit)
├── gunicorn_config.py        # Gunicorn configuration for production deployment
├── requirements.txt
├── .env.example
└── README.md
```

## 🔧 Setup

### Prerequisites
- Python 3.12+
- `uv` package manager (for Python dependencies)
- `bun` package manager (for Node.js dependencies in `agent-chat-ui`)

### Installation

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/your_username/project-samarth.git
    cd project-samarth
    ```

2.  **Set up Python environment:**
    ```bash
    uv pip install -r requirements.txt
    ```

3.  **Set up Node.js environment for the frontend:**
    ```bash
    cd agent-chat-ui
    bun install
    cd ..
    ```

4.  **Environment Variables:**
    Create a `.env` file in the root directory of the project, based on `.env.example`, and fill in your API keys:
    ```
    DATAGOVINDIA_API_KEY=your_data_gov_in_key
    GROQ_API_KEY=your_groq_key
    GOOGLE_API_KEY=your_google_key  # Optional, for Gemini
    ```

5.  **Data Preparation:**
    The project requires a vector index and metadata to function. Run the following scripts in order:
    ```bash
    python scripts/collect_metadata.py
    python scripts/collect_samples.py
    python scripts/collect_unique_values_paginated.py
    python scripts/bootstrap.py
    python scripts/build_vector_index.py
    ```
    These scripts will populate the `data/metadata/` directory and create the `chroma_db` (which is ignored by Git).

## 🚀 Running the Application

### Backend (FastAPI)

To run the FastAPI backend:

```bash
uvicorn api:app --host 0.0.0.0 --port 8000
```

For production deployment with Gunicorn:

```bash
gunicorn -c gunicorn_config.py api:app
```

### Frontend (React)

To run the React development server:

```bash
cd agent-chat-ui
bun start
```

The frontend will typically run on `http://localhost:3000`.

## 🏗️ Architecture

### 3-Agent System

The system employs a 3-agent architecture orchestrated by LangGraph to process user queries:

```
User Query
    ↓
┌─────────────────────────────────┐
│  Agent 1: Query Planner         │
│  - Decompose query (LLM)        │
│  - Select APIs (Hybrid RAG)     │
│  - Map filters                  │
│  - Generate variations          │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│  Agent 2: Data Retrieval        │
│  - Try filter variations        │
│  - Execute API calls            │
│  - Learn successful mappings    │
│  - Collect data                 │
└─────────────────────────────────┘
    ↓
┌─────────────────────────────────┐
│  Agent 3: Synthesis & Response  │
│  - Aggregate data               │
│  - Perform analysis (LLM)       │
│  - Generate response            │
│  - Add citations                │
└─────────────────────────────────┘
    ↓
Final Response with Citations
```

### Hybrid RAG (Vector + BM25)

The Query Planner uses a Hybrid RAG approach for robust API selection:

-   **Vector Search**: Semantic similarity using `all-MiniLM-L6-v2` embeddings (60% weight).
-   **BM25 Search**: Keyword matching for precise term relevance (40% weight).
-   **Combined Scoring**: Weighted sum of normalized scores for optimal retrieval.

## 🔑 Key Features

-   **Intelligent Query Planning**: Decomposes complex queries and selects relevant APIs.
-   **Dynamic Data Retrieval**: Executes API calls with smart variation strategies.
-   **Contextual Synthesis**: Aggregates data, performs analysis, and generates insightful responses with citations.
-   **Filter Mapping**: Automatically maps user concepts to API field names.
-   **Learning System**: Persists learned mappings across sessions for improved performance.
-   **Smart Variation Strategy**: Tries multiple parameter variations to overcome data inconsistencies.
-   **Robust Failure Detection**: Handles API call failures gracefully and retries with variations.

## 📊 Models Used

-   **LLM**: Groq's `llama-3.3-70b-versatile` for query decomposition and response generation.
-   **Embeddings**: `all-MiniLM-L6-v2` for vector search.
-   **Workflow Orchestration**: LangGraph.

## 🚀 Usage Examples (Python)

You can interact with the LangGraph workflow directly via Python:

```python
from agents.workflow import run_query
from utils.session_memory import SessionMemory

# Create session memory
memory = SessionMemory()

# Example: Simple query
result = run_query("What is cotton production in Maharashtra?", memory)
print("Response:", result['response'])
print("Citations:", result['citations'])

# Example: Comparison query
run_query("Compare rainfall in Maharashtra and Karnataka", memory)

# Example: Trend analysis
run_query("Analyze wheat production trend in Punjab over last 5 years", memory)

# Example: District-level query
run_query("Which district in Maharashtra has highest cotton production?", memory)

# Session memory persists learned mappings
# First query might learn "maharashtra" → "Maharashtra"
run_query("cotton in maharashtra", memory)
# Second query reuses the learned mapping
run_query("wheat in maharashtra", memory)
print("Learned Mappings:", memory.get_all_mappings())
```

## 🧪 Testing

To run the workflow tests:

```bash
python -m pytest tests/
```

Individual components can also be tested:

```bash
python -m utils.rag_tool          # Test Hybrid RAG
python -m utils.api_client        # Test API client
```

## 📄 License

This project is licensed under the MIT License.