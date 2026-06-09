# Music Teacher

An Azure AI Foundry-powered music teacher that teaches **everything** inside a specific piece the student chooses. Powered by "Leo Russo", a conservatory-trained musician turned teacher.

## Features

- **Piece analysis** — given any piece title, the system generates a structured concept map (key, form, harmonic devices, rhythmic motifs, etc.)
- **Progressive curriculum** — concepts are tracked from *pending* through *introduced*, *practiced*, to *mastered*
- **Conversational teaching** — Leo ties every concept to specific bars in the piece, verifies understanding before moving on, and summarises each session
- **Persistent memory** — SQLite-backed session state preserves conversation history and curriculum progress across restarts

## Project Structure

```
music-teacher/
├── backend/
│   ├── music_teacher/
│   │   ├── __init__.py
│   │   ├── azure_client.py       # Azure AI Foundry connection
│   │   ├── persona.py            # Leo Russo persona + system prompt builder
│   │   ├── curriculum.py         # Piece analysis + concept map + progression
│   │   ├── memory.py             # SQLite-backed session/curriculum state
│   │   └── server.py             # FastAPI chat endpoint
│   └── pyproject.toml
├── frontend/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── .env.example
└── README.md
```

## Setup

1. **Clone the repo**

   ```bash
   git clone https://github.com/CppDevVS2026/music-teacher.git
   cd music-teacher
   ```

2. **Create a `.env` file** from the example and fill in your Azure credentials:

   ```bash
   cp .env.example .env
   # Edit .env with your values
   ```

3. **Install the backend**

   ```bash
   cd backend
   pip install -e .
   ```

4. **Run the server**

   ```bash
   cd backend
   uvicorn music_teacher.server:app --reload
   ```

5. **Open the frontend**

   Navigate to `http://localhost:8000/app` in your browser (the frontend is served by FastAPI).

   Alternatively, open `frontend/index.html` directly — update the `API` variable in `app.js` to point at `http://localhost:8000` if serving the HTML separately.

## Environment Variables

| Variable | Description | Default |
| --- | --- | --- |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI resource endpoint | *(required)* |
| `AZURE_OPENAI_API_KEY` | API key for the Azure resource | *(required)* |
| `AZURE_OPENAI_DEPLOYMENT` | Model deployment name | `gpt-4o` |
| `AZURE_OPENAI_API_VERSION` | Azure API version | `2024-12-01-preview` |

## API Endpoints

| Method | Path | Description |
| --- | --- | --- |
| `POST` | `/session/start` | Create session, analyse piece, return concept map |
| `POST` | `/chat` | Continue conversation in an existing session |
| `GET` | `/session/{session_id}/progress` | Get concept map with current statuses |

## License

MIT
