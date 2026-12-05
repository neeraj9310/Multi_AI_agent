# AI Research Agent

An AI-powered multi-agent research application that searches the web,
extracts relevant information, generates a structured research report,
and evaluates the report using a critic chain.

## Overview

The application follows a four-stage research workflow:

1.  **Search Agent** -- uses the Tavily search tool to find recent and
    relevant information about a user-provided topic.
2.  **Reader Agent** -- selects a relevant URL from the search results
    and scrapes the page for deeper content.
3.  **Writer Chain** -- combines search results and scraped content to
    produce a structured Markdown research report.
4.  **Critic Chain** -- reviews the report for factual accuracy,
    research depth, source quality, structure, critical analysis, and
    writing quality.

The Flask backend exposes a streaming research endpoint. The frontend
can receive progress and results as the stages run.

## Features

-   Topic-based web research
-   Web search using Tavily
-   Web-page extraction using BeautifulSoup
-   Multi-agent workflow built with LangChain
-   LLM integration through OpenRouter
-   Structured research report generation
-   AI-based report evaluation and feedback
-   Flask backend with Server-Sent Events (SSE) streaming
-   Separate frontend and backend folders

## Technology Stack

  Area              Technologies
  ----------------- --------------------------------
  Language          Python
  LLM integration   OpenRouter, `langchain-openai`
  Agent framework   LangChain
  Search            Tavily
  Web scraping      BeautifulSoup4, lxml
  Backend           Flask
  Streaming         Server-Sent Events (SSE)
  Configuration     python-dotenv

## Project Structure

``` text
project_1/
├── Backend/
│   ├── agents.py
│   ├── pipeline.py
│   ├── server.py
│   └── tools.py
├── Frontend/
│   └── index.html
├── .env                  
├── .gitignore
├── requirements.txt
└── README.md
```

## How the Workflow Works

``` text
User enters a research topic
            |
            v
      Search Agent
   (Tavily web search)
            |
            v
      Reader Agent
 (selects and scrapes a URL)
            |
            v
       Writer Chain
 (creates a Markdown report)
            |
            v
       Critic Chain
 (scores and reviews report)
            |
            v
 Report and evaluation feedback
```

## Prerequisites

-   Python 3.10 or later is recommended.
-   A Tavily API key.
-   An OpenRouter API key.
-   Git (optional, for cloning the repository).

## Installation

### 1. Clone the repository

``` bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd project_1
```

If the project is already on your computer, open its root folder in your
terminal instead.

### 2. Create and activate a virtual environment

**Windows PowerShell:**

``` powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

``` bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

Run this command from the project root, where `requirements.txt` is
located:

``` bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root directory:

``` env
TAVILY_API_KEY=your_tavily_api_key
OPENROUTER_API_KEY=your_openrouter_api_key
```

Replace the example values with your own API keys.

**Security:** Never commit `.env` or publish API keys. The repository's
`.gitignore` should exclude `.env`. If a key has been exposed, revoke or
regenerate it with the provider.

## Run the Application

### Start the Flask backend

Run the command from the **project root**:

``` bash
python Backend/server.py
```

Then open:

``` text
http://127.0.0.1:5000
```

### Important: Frontend file path

The uploaded `server.py` currently serves `index.html` from the current
directory:

``` python
return send_from_directory(".", "index.html")
```

But in this project structure, `index.html` is inside `Frontend/`.
Update the route in `Backend/server.py` so it serves the correct file:

``` python
import os

@app.get("/")
def index():
    frontend_dir = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        "Frontend"
    )
    return send_from_directory(frontend_dir, "index.html")
```

Keep the existing Flask imports, including `send_from_directory`.

## API Endpoint

### Research stream

``` http
GET /api/research?topic=<research_topic>
```

The endpoint accepts a research topic and streams progress/results using
Server-Sent Events (`text/event-stream`).

The stream sends events for the stages:

-   `search`
-   `reader`
-   `writer`
-   `critic`
-   `done`

If an error occurs, the backend sends an `error` event containing the
error message.

Example local URL:

``` text
http://127.0.0.1:5000/api/research?topic=Artificial%20Intelligence
```

## Run the Command-Line Pipeline (Optional)

The project also includes a non-streaming pipeline in
`Backend/pipeline.py`.

From the project root, run:

``` bash
python -c "import sys; sys.path.insert(0, 'Backend'); from pipeline import run_research_pipeline; result = run_research_pipeline('Artificial Intelligence'); print(result['report'])"
```

This runs the research workflow in the terminal and returns the search
results, scraped content, generated report, and critic feedback in a
dictionary.

## Main Backend Files

  -----------------------------------------------------------------------
  File                                Responsibility
  ----------------------------------- -----------------------------------
  `agents.py`                         Configures the OpenRouter chat
                                      model, search and reader agents,
                                      writer chain, and critic chain.

  `tools.py`                          Provides the web-search and
                                      URL-scraping tools used by the
                                      agents.

  `pipeline.py`                       Runs the four research stages
                                      sequentially in a command-line
                                      workflow.

  `server.py`                         Runs the Flask application and
                                      streams research-stage updates to
                                      the frontend.
  -----------------------------------------------------------------------

## Research Report Structure

The writer chain is instructed to generate a report with these sections:

1.  Executive Summary
2.  Introduction
3.  Key Findings and Analysis
4.  Comparative Analysis
5.  Challenges and Limitations
6.  Future Scope and Opportunities
7.  Conclusion
8.  References and Sources

The critic chain evaluates the report using weighted criteria:

  Evaluation criterion                 Weight
  ---------------------------------- --------
  Factual Accuracy                        20%
  Research Depth                          20%
  Source Quality and Citations            20%
  Structure and Completeness              15%
  Critical Analysis                       15%
  Clarity and Professional Writing        10%

## Troubleshooting

-   **Missing API key:** Check that `.env` is in the project root and
    contains valid `TAVILY_API_KEY` and `OPENROUTER_API_KEY` values.
-   **Frontend page not found:** Confirm that the Flask `/` route points
    to the `Frontend` directory as shown above.
-   **Module not found:** Activate the virtual environment and run
    `pip install -r requirements.txt` from the project root.
-   **Search or model request fails:** Check API-key validity, provider
    limits, network access, and the error printed in the backend
    terminal.
-   **Port already in use:** Stop the other process using port `5000`,
    or configure Flask to use another available port.

## Security

-   Keep `.env` private.
-   Do not hard-code API keys in Python or frontend files.
-   Do not commit virtual environments, cache folders, or secret files.
-   Rotate any API key that has accidentally been shared or pushed to a
    public repository.

## Future Improvements

Potential extensions include adding persistent research history,
exporting reports to PDF, supporting multiple source pages, and
deploying the application to a production hosting platform.

## License

Add a license file and update this section if you intend to distribute
the project. No license is specified here.
