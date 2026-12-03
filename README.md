# Autonomous Research AI Agent

An AI-powered research assistant built with Python, LangChain, LangGraph, Groq, and Tavily. It automates the research process by generating research plans, gathering information from web sources, evaluating sources, and producing structured research reports.

## Project Overview

The Autonomous Research AI Agent is designed to simplify and automate topic-based research. Users enter a research topic, and the system follows a multi-step workflow to collect relevant information, organize findings, review the generated report, and provide downloadable results.

## Key Features

- **Automated Research Planning:** Generates research questions and search queries based on the given topic.
- **Web Search Integration:** Retrieves relevant information using the Tavily Search API.
- **AI-Powered Research:** Uses Groq-powered language models to analyze and synthesize information.
- **Multi-Step Agent Workflow:** Uses LangGraph to organize research tasks into a structured workflow.
- **Source Evaluation:** Performs basic checks on collected sources.
- **Citation Verification:** Checks report citations against available source IDs.
- **AI Report Review:** Reviews generated reports for weak evidence, unsupported claims, and missing citations.
- **PDF Document Analysis:** Extracts text from uploaded PDF documents.
- **Report Generation:** Produces structured reports with summaries, findings, conclusions, and limitations.
- **PDF Export:** Allows users to download research reports.
- **Research History:** Stores previous research results using SQLite.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| LangChain | LLM integration and application development |
| LangGraph | Multi-step agent workflow |
| Groq | LLM inference |
| Tavily API | Web search and information retrieval |
| Streamlit | Interactive web application |
| Pydantic | Structured data validation |
| SQLite | Research history storage |
| PyMuPDF | PDF text extraction |
| ReportLab | PDF report generation |

## Project Architecture

The research workflow follows these main stages:

1. User enters a research topic.
2. Planner generates research questions and search queries.
3. Researcher collects information from web sources and uploaded PDFs.
4. Verification performs basic source checks.
5. Writer generates a structured research report.
6. Reviewer evaluates the report and its citations.
7. The workflow returns the review status and research results.
8. Users can download reports and access saved research history.

## Project Structure

```text
autonomous-research-ai-agent/
│
├── research_agent/
│   ├── research_agent/
│   │   ├── pdf_reader.py
│   │   └── workflow.py
│   ├── agent.py
│   ├── history.py
│   ├── pdf_export.py
│   ├── schemas.py
│   ├── tools.py
│   └── workflow.py
│
├── tests/
│   └── test_agent.py
│
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
└── test_groq.py
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/mohibul021-7/autonomous-research-ai-agent.git
cd autonomous-research-ai-agent
```

### 2. Create a Virtual Environment

```bash
python3 -m venv .venv
```

Activate it on macOS or Linux:

```bash
source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python3 -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root directory and add your API credentials:

```env
GROQ_API_KEY=your_groq_api_key
TAVILY_API_KEY=your_tavily_api_key
GROQ_MODEL=openai/gpt-oss-20b
MAX_SEARCH_RESULTS=5
MAX_RESEARCH_QUERIES=4
```

Get your API credentials from:

- Groq: https://console.groq.com/keys
- Tavily: https://app.tavily.com/

**Important:** Never upload your `.env` file or expose API credentials on GitHub.

### 5. Run the Application

```bash
python3 -m streamlit run app.py
```

Open the local URL displayed in your terminal, usually:

```text
http://localhost:8501
```

## Running Tests

Run the project tests using:

```bash
python3 -m unittest discover -s tests -v
```

## Future Improvements

- Advanced multi-agent collaboration.
- Improved source credibility and factual verification.
- Iterative report revision based on reviewer feedback.
- More research export formats.
- Enhanced research planning and report customization.

## Author

**Mohibul Hassan**

GitHub: https://github.com/mohibul021-7

---

*This project is developed as an AI research automation project using Python, Large Language Models, and agent-based workflows.*
