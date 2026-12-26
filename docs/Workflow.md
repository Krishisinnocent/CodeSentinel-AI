                         ┌───────────────┐
                         │     START     │
                         └───────┬───────┘
                                 │
                                 ▼
                    ┌────────────────────────┐
                    │ User Authentication    │
                    │ + Authorization        │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │ Create / Select Project│
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │ Add GitHub Repository  │
                    └───────────┬────────────┘
                                │
                                ▼
                    ┌────────────────────────┐
                    │ Validate Repository    │
                    │ URL + Access + Scope   │
                    └───────────┬────────────┘
                                │
                         ┌──────▼──────┐
                         │ Valid?      │
                         └───┬─────┬───┘
                             │YES  │NO
                             │     └──────► ERROR
                             ▼
                  ┌─────────────────────────┐
                  │ Create Analysis Record  │
                  │ Status = QUEUED         │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Queue Analysis Job      │
                  │ Redis + Celery          │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Create Isolated          │
                  │ Temporary Workspace      │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Secure Repository Fetch  │
                  │ + Resource Limits       │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Validate Repository      │
                  │ Size / Files / Paths    │
                  │ Symlinks / Scope        │
                  └────────────┬────────────┘
                               │
                        ┌──────▼──────┐
                        │ Safe?       │
                        └───┬─────┬───┘
                            │YES  │NO
                            │     └──────► ERROR
                            ▼
                  ┌─────────────────────────┐
                  │ Detect Languages        │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Repository Indexing     │
                  │ Files / Functions /     │
                  │ Structure / Metadata    │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Select Static Analyzers │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Run Static Analysis     │
                  │ Semgrep / Bandit / Ruff │
                  │ ESLint / Tree-sitter    │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Validate Analyzer       │
                  │ Results                 │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Normalize Findings      │
                  │ Common Finding Schema   │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Deduplicate Findings    │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Store Deterministic     │
                  │ Findings                │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Findings Available?     │
                  └────────────┬────────────┘
                               │
                     ┌─────────┴─────────┐
                     │                   │
                    YES                  NO
                     │                   │
                     │                   ▼
                     │        ┌────────────────────┐
                     │        │ No deterministic   │
                     │        │ findings detected  │
                     │        └─────────┬──────────┘
                     │                  │
                     └──────────┬───────┘
                                │
                                ▼
                  ┌─────────────────────────┐
                  │ Build Minimal Code      │
                  │ Context / Evidence     │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Secret Redaction        │
                  │ + Prompt Injection      │
                  │ Defense                 │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ AI Usage / Quota Check  │
                  │ Token / Rate / Limits   │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ LangGraph Orchestrator  │
                  └────────────┬────────────┘
                               │
                               ▼
                  ┌─────────────────────────┐
                  │ Agent Routing / Planning│
                  └────────────┬────────────┘
                               │
                 ┌─────────────┼─────────────┐
                 │             │             │
                 ▼             ▼             ▼
          ┌────────────┐ ┌────────────┐ ┌──────────────┐
          │ Security  │ │ Code       │ │ Architecture │
          │ Agent     │ │ Quality    │ │ Agent        │
          └─────┬──────┘ │ Agent      │ └──────┬───────┘
                │        └─────┬──────┘        │
                │              │               │
                └──────────────┼───────────────┘
                               │
                    ┌──────────▼──────────┐
                    │ Testing / Dependency│
                    │ Agents              │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ AI Provider Manager  │
                    │ Gemini / Groq /      │
                    │ Ollama               │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Validate AI Output   │
                    │ Schema + Evidence    │
                    └──────────┬──────────┘
                               │
                        ┌──────▼──────┐
                        │ Valid?      │
                        └───┬─────┬───┘
                            │YES  │NO
                            │     └──► Retry / Fallback
                            ▼
                    ┌─────────────────────┐
                    │ Finding Merger      │
                    │ + Deduplication     │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Lead Engineer       │
                    │ Review & Synthesis  │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Final Findings      │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Scoring Engine      │
                    │ Security / Quality  │
                    │ Architecture / Test │
                    │ Dependencies        │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Generate Final      │
                    │ Report              │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Store Findings +    │
                    │ AI Results + Score  │
                    │ + Report            │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Cleanup Temporary    │
                    │ Workspace            │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ Analysis Status     │
                    │ = COMPLETED        │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ WebSocket / Polling │
                    │ Completion Event    │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ React Dashboard     │
                    │                     │
                    │ Score               │
                    │ Findings            │
                    │ Evidence            │
                    │ AI Explanation      │
                    │ Recommendations     │
                    │ Report              │
                    └──────────┬──────────┘
                               │
                               ▼
                    ┌─────────────────────┐
                    │ User Reviews        │
                    │ Results             │
                    └──────────┬──────────┘
                               │
                               ▼
                         ┌───────────┐
                         │    END    │
                         └───────────┘