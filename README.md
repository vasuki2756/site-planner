# site-planner

An AI-powered site-planner where users upload their tasks and the AI generates an optimized plan for the next day.

---

## Workflow Diagram

The following diagram shows the end-to-end user workflow — from uploading tasks to receiving the AI-generated daily plan.

```mermaid
flowchart TD
    A([User]) --> B[Open Site Planner App]
    B --> C[Upload / Enter Tasks]
    C --> D{Tasks Valid?}
    D -- No --> E[Show Validation Error]
    E --> C
    D -- Yes --> F[Submit Tasks to Backend]
    F --> G[Backend Receives Task List]
    G --> H[Prepare Prompt for AI]
    H --> I[Call AI / LLM API]
    I --> J[AI Generates Next-Day Plan]
    J --> K[Backend Post-Processes Response]
    K --> L[Return Plan to Frontend]
    L --> M[Display Scheduled Plan to User]
    M --> N{User Satisfied?}
    N -- No, Regenerate --> F
    N -- Yes --> O([User Saves / Exports Plan])
```

---

## Technical Architecture Diagram

The following diagram illustrates how the different technical layers and components interact with each other.

```mermaid
graph TB
    subgraph Client["🖥️  Frontend (Browser)"]
        UI[Task Input / Upload UI]
        Renderer[Plan Renderer / Calendar View]
        API_Client[API Client / HTTP Layer]
    end

    subgraph Server["⚙️  Backend Server"]
        Router[API Router]
        TaskController[Task Controller]
        PlanController[Plan Controller]
        PromptBuilder[Prompt Builder]
        ResponseParser[Response Parser]
        Auth[Auth Middleware]
    end

    subgraph AI["🤖  AI Layer"]
        LLM[LLM / AI API\ne.g. OpenAI GPT]
    end

    subgraph Storage["🗄️  Storage"]
        DB[(Database\nTasks & Plans)]
        FileStore[(File Storage\nUploaded Files)]
    end

    %% Client → Server
    UI -->|HTTP POST /tasks| API_Client
    API_Client -->|REST Request| Router
    Router --> Auth
    Auth --> TaskController
    Auth --> PlanController

    %% Server internal flow
    TaskController -->|Store tasks| DB
    TaskController -->|Store files| FileStore
    TaskController -->|Trigger plan generation| PlanController
    PlanController --> PromptBuilder
    PromptBuilder -->|Structured prompt| LLM
    LLM -->|Raw AI response| ResponseParser
    ResponseParser -->|Structured plan| DB
    PlanController -->|Return plan JSON| Router

    %% Server → Client
    Router -->|HTTP Response| API_Client
    API_Client --> Renderer

    %% Storage reads
    PlanController -->|Read stored tasks| DB
```

---

## Key Components

| Component | Role |
|---|---|
| **Task Input UI** | Allows users to type or upload a list of tasks for the next day |
| **API Client** | Handles all HTTP communication between the browser and the backend |
| **Task Controller** | Validates, stores, and manages incoming tasks |
| **Prompt Builder** | Converts the stored task list into a well-structured prompt for the AI |
| **LLM / AI API** | External AI model (e.g. OpenAI GPT) that generates the optimized daily schedule |
| **Response Parser** | Transforms the raw AI text output into a structured plan object |
| **Plan Renderer** | Displays the final AI-generated plan to the user in a readable format |
| **Database** | Persists tasks and generated plans for retrieval and history |
| **File Storage** | Stores any task files uploaded by the user |
