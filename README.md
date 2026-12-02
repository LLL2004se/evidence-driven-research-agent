# Evidence-Driven Research Agent

An AI-powered research application that searches the web, gathers supporting evidence, verifies claims, identifies contradictions, and generates structured research reports with citations.

<p align="center">
  <a href="https://evidence-driven-research-agent.onrender.com">Live Application</a> •
  <a href="https://evidence-driven-research-agent.onrender.com/docs">API Documentation</a>
</p>

---

## Overview

The Evidence-Driven Research Agent is designed to make AI-generated research more transparent and reliable.

Instead of simply generating answers, the system retrieves relevant information, evaluates claims against available evidence, validates citations, and highlights unsupported findings.

Users can submit research questions through a web interface and receive structured reports.

## Features

- **AI-Powered Research:** Uses Groq-powered language models to assist with research and report generation.
- **Web Search:** Retrieves relevant information using the Tavily search API.
- **Evidence Collection:** Organizes retrieved sources and evidence excerpts.
- **Claim Verification:** Checks whether research claims are supported by the available evidence.
- **Citation Validation:** Identifies and validates citations.
- **Contradiction Detection:** Highlights conflicting information.
- **Uncertainty Identification:** Reports unsupported claims and insufficient evidence.
- **Asynchronous Processing:** Processes research jobs in the background.
- **Interactive Web Interface:** Submit questions and view research reports.
- **Report Export:** Download generated research reports.
- **Database Support:** SQLite for local development and PostgreSQL for deployment.
- **API Documentation:** Interactive Swagger documentation.

## Technology Stack

| Category | Technologies |
|---|---|
| Language | Python |
| Backend | FastAPI |
| AI / LLM | Groq API |
| Web Search | Tavily API |
| Validation | Pydantic |
| Database | PostgreSQL, SQLite |
| Frontend | HTML, CSS, JavaScript |
| Testing | Pytest |
| Deployment | Render |

## Architecture

```text
                 User
                   |
                   v
          Web Interface
                   |
                   v
             FastAPI API
                   |
                   v
          Research Job Manager
                   |
                   v
            Research Engine
                   |
          +--------+--------+
          |                 |
          v                 v
      Tavily Search      Groq LLM
          |                 |
          v                 v
     Evidence Sources   AI Analysis
          |                 |
          +--------+--------+
                   |
                   v
          Claim Verification
                   |
                   v
          Citation Validation
                   |
                   v
        Structured Research Report
                   |
          +--------+--------+
          |                 |
          v                 v
       Database         User Interface
```

## Project Structure

```text
evidence-driven-research-agent/
│
├── app/
│   ├── database/
│   │   └── storage.py
│   ├── verification/
│   │   └── verifier.py
│   ├── schemas.py
│   ├── main.py
│   ├── config.py
│   ├── static/
│   │   └── index.html
│   └── ...
│
├── tests/
│   ├── test_api.py
│   ├── test_storage.py
│   ├── test_verifier.py
│   └── ...
│
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/LLL2004se/evidence-driven-research-agent.git

cd evidence-driven-research-agent
```

### 2. Create a virtual environment

**Windows:**

```bash
python -m venv .venv

.venv\Scripts\activate
```

**Linux / macOS:**

```bash
python3 -m venv .venv

source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the required API credentials:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
DATABASE_URL=
```

For local development, leave `DATABASE_URL` empty to use SQLite.

For PostgreSQL deployment, configure your PostgreSQL connection string through the deployment platform's environment variables.

**Important:** Never commit your `.env` file or expose API keys publicly.

### 5. Run the application

```bash
uvicorn app.main:app --reload
```

### 6. Open the application

- Web Interface: http://127.0.0.1:8000
- Swagger API Docs: http://127.0.0.1:8000/docs
- Health Check: http://127.0.0.1:8000/health

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Web application |
| GET | `/health` | Application health check |
| POST | `/research` | Submit a research request |
| GET | `/research/{job_id}` | Retrieve research job status and results |
| GET | `/research/{job_id}/report` | Download research report |

### Example Research Request

```json
{
  "question": "Explain how PostgreSQL stores and retrieves relational data.",
  "domain": "technical research",
  "source_urls": []
}
```

Submit the request through `POST /research`.

The API returns a research job ID that can be used to retrieve the job's status and results.

## Running Tests

Run the complete test suite:

```bash
python -m pytest -v
```

## Live Deployment

**Live Application:**  
https://evidence-driven-research-agent.onrender.com

**Swagger Documentation:**  
https://evidence-driven-research-agent.onrender.com/docs

The application is deployed on Render with PostgreSQL database support.

## Future Improvements

- Multi-agent research orchestration.
- Advanced source credibility scoring.
- Semantic search using vector databases.
- Improved evidence ranking and retrieval.
- More comprehensive fact-checking.
- Research history and user authentication.
- Additional export formats such as PDF.

## Project Goals

The primary goal is to improve the reliability and transparency of AI-assisted research by connecting generated claims to supporting evidence and clearly identifying uncertainty.

## License

This project is available under the MIT License. If you intend to use this license, add a corresponding `LICENSE` file to the repository.

---

**Built with Python, FastAPI, Groq, and Tavily.**
