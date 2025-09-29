
```mermaid
graph TD
    subgraph User
        A[Student]
        B[Teacher]
    end

    subgraph "NABHA SIH Application (Flask)"
        C[/"/register"] --> D{Database};
        E[/"/login"] --> D;
        F[/"/"] --> D;
        G[/"/section/{id}"] --> D;
        H[/"/ask"] --> I{Search Index};
        I --> D;
        J[/"/quiz"] --> D;
        K[/"/export"] --> D;
        L[/"/teacher_dashboard"] --> D;
        M[/"/peer_ask"] --> D;
        N[/"/peer_questions"] --> D;
        O[/"/peer_chat/{id}"] --> D;
        P[SocketIO] --> A;
    end

    subgraph "Data Storage"
        D[(SQLite Database)]
    end

    subgraph "Search"
        I
    end

    A --> E;
    A --> C;
    A --> F;
    A --> G;
    A --> H;
    A --> J;
    A --> K;
    A --> M;
    A --> N;
    A --> O;

    B --> E;
    B --> L;
    B --> K;

    L --> D;

    style A fill:#f9f,stroke:#333,stroke-width:2px;
    style B fill:#ccf,stroke:#333,stroke-width:2px;
```

### Explanation of the Diagram:

*   **User Roles:** The diagram shows two main user roles: **Student** and **Teacher**.
*   **Application Routes:** The central part of the diagram represents the Flask application and its routes (e.g., `/login`, `/register`, `/quiz`).
*   **Data Flow:**
    *   Arrows from the user roles to the application routes indicate which roles can access which features.
    *   Arrows from the application routes to the **Database** and **Search Index** show how the application interacts with the data storage and search components.
    *   For example, when a user accesses the `/quiz` route, the application retrieves quiz questions from the database and stores the user's progress back in the database.
*   **Real-time Communication:** The **SocketIO** component sends real-time notifications to the **Student** user for new answers in the peer-to-peer Q&A.
*   **Teacher-Specific Functionality:** The **Teacher** role has access to the `/teacher_dashboard`, which allows them to view student progress and manage the AI Tutor's Q&A data.

This diagram provides a high-level overview of the application's architecture and how different components interact with each other. You can use this along with the detailed text description to explain the workflow to your examiner.
