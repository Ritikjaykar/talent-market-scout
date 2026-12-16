# Talent Market Scout – Project Write-Up

## 1. Project Overview

Talent Market Scout is a job-market research application designed to help users understand hiring trends for a specific job role and location. It collects relevant job postings, processes available market data, and generates a structured report containing insights about hiring demand, salaries, skills, employers, and recommendations.

The application combines a React-based frontend with a Python FastAPI backend. LangGraph manages the research workflow, while Pydantic models validate and structure the report. Job listings are retrieved through the Adzuna Jobs API, with SQLite used for application data and session metadata.

The workflow is designed around multiple stages: validating the request, clarifying ambiguous information, preparing a research plan, collecting job postings, checking result availability, analysing the collected data, and generating the final report.

## 2. System Architecture

The application follows a frontend-backend architecture, with LangGraph coordinating the backend research process.

### Architecture Diagram

```mermaid
flowchart TB
    U["User"] --> FE["React + Vite Frontend"]
    FE --> API["FastAPI Backend"]
    API --> G["LangGraph Research Workflow"]

    G --> V["Request Validation"]
    V --> H["Human-in-the-Loop"]
    H --> P["Research Plan"]
    P --> J["Adzuna Jobs API Tool"]
    J --> D["Job Data Processing"]
    D --> A["Market Analysis"]
    A --> M["Pydantic Report Model"]

    M --> R["JSON / Markdown Report"]
    R --> API
    API --> FE

    API --> DB[("SQLite Database")]
```

### Technology Stack

| Component | Technology | Responsibility |
|---|---|---|
| Frontend | React, Vite | User interface and research interaction |
| Backend | Python, FastAPI | API endpoints and application logic |
| Workflow orchestration | LangGraph | Research workflow and conditional routing |
| Job data source | Adzuna API | Job-posting retrieval |
| Data validation | Pydantic | Structured request and report validation |
| Database | SQLite | Session and report-related metadata |
| LLM capability | Google Gemini adapter | Available for future workflow integration |

### Research Workflow

The backend uses a LangGraph `StateGraph` to coordinate the research process. Each stage operates on shared research state, allowing the workflow to maintain information as it progresses.

The current implementation uses deterministic Python logic and data-processing methods for its main research and analysis stages. Although a Gemini model adapter is present, the active research workflow does not currently use Gemini-powered reasoning or model-directed tool calling.

## 3. Human-in-the-Loop

Human-in-the-Loop (HITL) allows users to participate in important workflow decisions rather than leaving the entire process to automatic execution.

LangGraph's `interrupt()` mechanism pauses execution when user input or approval is required. The backend resumes the workflow using `Command(resume=...)` and the same thread identifier.

### HITL Workflow Diagram

```mermaid
flowchart TD
    A["User submits research request"] --> B["Validate request"]
    B --> C{"Role sufficiently clear?"}

    C -- "No" --> D["Pause using interrupt()"]
    D --> E["Ask user for clarification"]
    E --> F["Resume using Command(resume=...)"]
    F --> C

    C -- "Yes" --> G["Prepare research plan"]
    G --> H{"Plan approval enabled?"}

    H -- "Yes" --> I["Pause for user approval"]
    I --> J["User approves or responds"]
    J --> K["Resume workflow"]

    H -- "No" --> L["Continue automatically"]
    K --> M["Collect job postings"]
    L --> M
```

### How It Works

**1. Request clarification**

When the role is considered unclear by the current validation logic, the workflow pauses and requests additional information from the user.

**2. Research-plan approval**

The application also supports a second pause where the user can review and approve the proposed research plan before job collection continues.

**3. Workflow resumption**

After receiving the user's response, the backend resumes the existing workflow using the same thread identifier and the supplied resume value.

This approach gives users control over important decisions while allowing the remaining research stages to execute automatically.

*Implementation note: Location is required by the current request schema. The active clarification logic primarily evaluates role clarity; it does not independently ask for a missing location after request validation.*

## 4. Research Workflow and Job Analysis

Once the request and research plan are ready, the application retrieves job postings through the Adzuna API.

The workflow checks whether the collected postings meet the minimum result threshold. If the number of results is insufficient, it can broaden the search and retry, with a maximum of two retries.

Collected postings are deduplicated using job URLs or a combination of job title, company, and location.

The analysis stage processes the available postings and generates insights such as:

- Hiring demand and posting distribution.
- Salary information where available.
- Frequently occurring skills.
- Employers actively advertising relevant positions.
- Market observations and recommendations.

The current analysis relies primarily on predefined keyword matching, aliases, and Python-based processing rather than Gemini-powered interpretation.

### Job Collection and Retry Diagram

```mermaid
flowchart TD
    A["Start job collection"] --> B["Search Adzuna API"]
    B --> C["Deduplicate postings"]
    C --> D{"Enough postings?"}

    D -- "Yes" --> E["Analyse collected data"]
    D -- "No" --> F{"Retries remaining?"}

    F -- "Yes" --> G["Broaden search criteria"]
    G --> B

    F -- "No" --> H["Continue with available results"]
    H --> E

    E --> I["Generate structured report"]
```

## 5. Failure Modes and Handling

The application includes handling for several situations that can affect research quality.

| Failure Scenario | Current Handling |
|---|---|
| Unclear job role | Workflow requests clarification |
| Insufficient job postings | Search can be broadened, with up to two retries |
| Duplicate job listings | Deduplication using URL or title, company, and location |
| Job API errors | Errors and warnings are captured |
| Missing salary information | Analysis uses available salary data and acknowledges gaps |
| Limited market coverage | Report is based on the postings collected during that research run |

### Limitations and Reliability

The quality of the final report depends on the availability, relevance, and completeness of the collected job postings.

Salary information may be incomplete, and salary values across different currencies and locations are not fully normalised. The report should therefore be interpreted as an indication of the available job-market data rather than a complete representation of the entire hiring market.

The current workflow also uses an in-memory LangGraph checkpointer. Consequently, paused workflow checkpoints may not survive a backend restart.

## 6. Report Generation and Output

After the analysis stage, the application validates the final research report using Pydantic models.

The backend supports structured JSON output and Markdown report generation. These formats make the results suitable for both application rendering and further processing.

The report is designed to include:

- Research summary.
- Hiring demand insights.
- Salary observations.
- In-demand skills.
- Relevant employers.
- Market insights.
- Recommendations.

The frontend provides a report interface, while the backend exposes endpoints for retrieving and exporting report data.

## 7. What's Next

The next development phase will focus on improving the intelligence, reliability, and scalability of the application.

**1. Gemini API Integration**

Integrate Gemini into the active LangGraph workflow for better understanding of research requests, contextual job analysis, and more meaningful market insights. This would also allow model-directed tool calling instead of relying entirely on predefined logic.

**2. Additional Job Data Sources**

Integrate more job APIs and data providers to improve market coverage and reduce dependency on a single source.

**3. Better Job Relevance Detection**

Introduce semantic relevance checking to identify unrelated postings and improve the quality of collected data.

**4. Salary Normalisation**

Improve salary calculations by accounting for currencies, locations, pay periods, and differences in compensation formats.

**5. Parallel Processing**

Explore LangGraph's `Send` API to distribute analysis across multiple batches and improve processing efficiency for larger datasets.

**6. Persistent Workflow Storage**

Replace or supplement the in-memory checkpointer with persistent checkpoint storage so interrupted research sessions can survive backend restarts.

**7. Historical Market Comparison**

Store previous reports and introduce comparison features to help users understand how hiring demand, skills, and salary trends change over time.

## 8. Conclusion

Talent Market Scout demonstrates how a structured research workflow can combine job-data retrieval, conditional execution, human-in-the-loop interaction, data validation, and report generation.

The current implementation provides a working foundation for job-market research. Future improvements will focus on integrating LLM-powered reasoning, expanding data coverage, improving analysis quality, and making the workflow more scalable and persistent.