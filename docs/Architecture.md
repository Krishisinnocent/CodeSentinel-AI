                         ┌──────────────────────────┐
                         │       CodeSentinel        │
                         │ AI Software Project Audit │
                         └────────────┬─────────────┘
                                      │
                ┌─────────────────────┴─────────────────────┐
                │                                           │
      ┌─────────▼─────────┐                       ┌─────────▼─────────┐
      │ Presentation Layer │                       │ Authentication &  │
      │                    │                       │ Authorization     │
      │         React     │                       │                  │
      │ Dashboard          │                       │ Users / Projects │
      └─────────┬──────────┘                       │ Access Control   │
                │                                  └─────────┬────────┘
                └────────────────────┬───────────────────────┘
                                     │
                           ┌─────────▼──────────┐
                           │   FastAPI Backend  │
                           │    API Layer       │
                           └─────────┬──────────┘
                                     │
              ┌──────────────────────┼──────────────────────┐
              │                      │                      │
      ┌───────▼───────┐      ┌──────▼──────┐       ┌──────▼───────┐
      │ Project       │      │ Job /       │       │ Findings /   │
      │ Management    │      │ Analysis    │       │ Report API   │
      │               │      │ Management  │       │              │
      └───────┬───────┘      └──────┬──────┘       └──────────────┘
              │                     │
              │              Async Analysis
              │                     │
              │              ┌──────▼──────┐
              │              │ Redis Queue │
              │              │ + Celery    │
              │              └──────┬──────┘
              │                     │
              │              ┌──────▼──────┐
              │              │ Celery      │
              │              │ Workers     │
              │              └──────┬──────┘
              │                     │
              └─────────────────────┼─────────────────────────────┐
                                    │                             │
                    ┌───────────────▼───────────────┐             │
                    │      SECURITY / ISOLATION      │             │
                    │                                │             │
                    │ Input Validation                │             │
                    │ Repository Isolation            │             │
                    │ Path Traversal Protection       │             │
                    │ Command Restrictions            │             │
                    │ Secret Redaction                │             │
                    │ Prompt Injection Defense        │             │
                    │ Resource / Token Limits        │             │
                    └───────────────┬────────────────┘             │
                                    │                              │
                    ┌───────────────▼────────────────┐             │
                    │       DETERMINISTIC LAYER       │             │
                    │                                │             │
                    │ GitHub Integration              │             │
                    │ Repository Manager              │             │
                    │ Workspace / Sandbox Manager     │             │
                    │ Language Detection              │             │
                    │ Repository Indexer              │             │
                    │ Static Analyzers                │             │
                    │                                │             │
                    │ Semgrep / Ruff / Bandit         │             │
                    │ ESLint / Tree-sitter            │             │
                    └───────────────┬────────────────┘             │
                                    │                              │
                              Raw Findings                         │
                                    │                              │
                    ┌───────────────▼────────────────┐             │
                    │      FINDING NORMALIZER         │             │
                    │                                │             │
                    │ Common Finding Contract         │             │
                    │ Deduplication                   │             │
                    │ Severity Normalization          │             │
                    │ Evidence Extraction             │             │
                    └───────────────┬────────────────┘             │
                                    │                              │
                         ┌──────────▼──────────┐                   │
                         │   CODE CONTEXT      │                   │
                         │      BUILDER        │                   │
                         │                     │                   │
                         │ Relevant Files      │                   │
                         │ Functions           │                   │
                         │ Snippets            │                   │
                         │ Repository Context  │                   │
                         └──────────┬──────────┘                   │
                                    │                              │
                         ┌──────────▼──────────┐                   │
                         │   AI ORCHESTRATOR   │                   │
                         │     LangGraph       │                   │
                         └──────────┬──────────┘                   │
                                    │
             ┌──────────────────────┼────────────────────────┐
             │                      │                        │
      ┌──────▼───────┐      ┌──────▼───────┐       ┌───────▼────────┐
      │ Security     │      │ Code Quality │       │ Architecture   │
      │ Agent        │      │ Agent        │       │ Agent          │
      └──────┬───────┘      └──────┬───────┘       └───────┬────────┘
             │                      │                       │
             └──────────────────────┼───────────────────────┘
                                    │
                          ┌─────────▼─────────┐
                          │ Testing Agent     │
                          │ Dependency Agent  │
                          └─────────┬─────────┘
                                    │
                          ┌─────────▼─────────┐
                          │ Finding Merger    │
                          │ / Deduplicator    │
                          └─────────┬─────────┘
                                    │
                          ┌─────────▼─────────┐
                          │   Lead Reviewer   │
                          │                   │
                          │ Validate findings│
                          │ Resolve conflicts │
                          │ Prioritize issues │
                          │ Generate summary  │
                          └─────────┬─────────┘
                                    │
                          ┌─────────▼─────────┐
                          │  Scoring Engine   │
                          │                   │
                          │ Security          │
                          │ Quality           │
                          │ Architecture      │
                          │ Testing           │
                          │ Dependencies      │
                          └─────────┬─────────┘
                                    │
                          ┌─────────▼─────────┐
                          │ Report Generator  │
                          │                   │
                          │ Findings          │
                          │ Evidence          │
                          │ Severity          │
                          │ Score             │
                          │ Recommendations   │
                          └─────────┬─────────┘
                                    │
                          ┌─────────▼─────────┐
                          │    PostgreSQL     │
                          │                   │
                          │ Users             │
                          │ Projects          │
                          │ Repositories      │
                          │ Analyses          │
                          │ Jobs              │
                          │ Findings          │
                          │ AI Interpretations│
                          │ Scores            │
                          │ Reports           │
                          └─────────┬─────────┘
                                    │
                          ┌─────────▼─────────┐
                          │ React Dashboard   │
                          │                   │
                          │ Progress          │
                          │ Findings          │
                          │ Code Evidence     │
                          │ AI Explanations   │
                          │ Score             │
                          │ Reports           │
                          │ History            │
                          │ Commit Comparison │
                          └───────────────────┘


             ┌───────────────────────────────────────┐
             │          AI PROVIDER MANAGER          │
             │                                       │
             │ Gemini API │ Groq API │ Ollama Local  │
             │                                       │
             │ Provider selection / fallback /       │
             │ model configuration / token limits    │
             └───────────────────────────────────────┘