# AIQA — Generative QA Engineering System for GoDark Exchange

AIQA is a Generative QA Engineering System built around a canonical model of an application's modules, capabilities, interfaces, risks, and observed behaviors.

> **Key Architectural Principle:**
> 
> *AI generates hypotheses about how the system could fail; deterministic test executors prove or disprove those hypotheses.*
> 
> **Agents reason. Tools execute.**

---

## Architecture

```text
Discover ──> Model ──> Hypothesize ──> Generate ──> Execute ──> Observe ──> Judge ──> Learn ──> Evolve
   ▲                                                                                              │
   └──────────────────────────────────────────────────────────────────────────────────────────────┘
```

1. **Module Intelligence Layer** (`aiqa/src/knowledge/models.py`): Pydantic-like declarative contracts for `ModuleProfile`, `Feature`, `APIContract`, `UISurface`, `StateTransition`, `DataEntity`, `RiskProfile`, and `TestCase`.
2. **Deterministic Discovery** (`aiqa/src/discovery/`): Extracts features, APIs, UI surfaces, state transitions, and error codes (`7001`, `3008`, `2001`–`2026`, `1401`–`1403`, `1500`–`1503`) from module specifications (`modules/`).
3. **QA Knowledge Graph** (`aiqa/src/knowledge/module_graph.py`): Models cross-module dependencies, state machines, and blast radius.
4. **Dynamic Risk Engine** (`aiqa/src/knowledge/risk_engine.py`): Computes multi-factor risk scores ($\text{Risk} = \text{crit} \times \text{freq} \times \text{deps} \times \text{failures} \times \text{attack\_surface} \times \text{complexity} \times \text{test\_gap}$) to allocate compute.
5. **Perspective Testing Agents** (`aiqa/src/agents/`):
   - **Test Strategist**: Allocates testing budgets and analyzes systemic failure modes.
   - **Exploratory Agent**: Reasons across 12 human failure vectors (boundary values, sequence inversions, race conditions, repeated clicks, weird navigation, stale state).
   - **API Agent**: Generates systematic hypotheses A01 through A15 per endpoint.
   - **Security Agent**: Policy-bounded multi-identity testing (User A vs User B IDOR, token replay, privilege escalation, injection probes).
   - **Performance Agent**: Workload modeling (burst traffic, stream saturation, p95/p99 assertions).
   - **UI Agent**: State-aware workflows, path mutations (Back/Forward, layout density switching Basic/Balanced/Pro, mobile viewports).
   - **Reliability Agent**: Connection honesty, false success detection (offline toast alerts, empty clipboard copy), stale oracle price protection.
   - **Failure Analyzer**: Root-cause diagnosis and executable reproduction recipes.
6. **Test Mutation Engine** (`aiqa/src/generation/mutation_engine.py`): 9 mutation operators expanding test search space.
7. **Adaptive Test Evolution Loop** (`aiqa/src/evaluation/evolution_loop.py`): Spawns targeted follow-up experiments (183-A through 183-F) upon observing anomalies.
8. **Deterministic Simulation & Runners** (`aiqa/src/execution/`): High-fidelity in-memory GoDark exchange engine and deterministic runners.
9. **QA Judge & Coverage** (`aiqa/src/evaluation/`): Evaluates actual wire evidence, verifies contracts, and computes multi-dimensional coverage.

---

## Quickstart & CLI

Make executable:
```bash
chmod +x aiqa_cli
```

### 1. Discover Modules
```bash
./aiqa_cli discover
```

### 2. View Dynamic Risk Scoring
```bash
./aiqa_cli risk
```

### 3. Plan a Testing Strategy
```bash
./aiqa_cli plan --module m4_order_entry --budget 25
```

### 4. The Killer Capability: Autonomous State Space Exploration
```bash
./aiqa_cli explore --module m2_funds --depth 3 --budget 60
```

### 5. Demonstrate the 9 Mutation Strategies
```bash
./aiqa_cli mutate
```

### 6. Generate Executive Report
```bash
./aiqa_cli report
```

### 7. Run Complete Unit & Integration Test Suite
```bash
python3 -m unittest tests/test_aiqa_system.py -v
```

---

## Project Structure

```text
.
├── Modules/                     # Original 9 .md.docx worksheet specifications
├── modules/                     # Extracted canonical module specifications
│   ├── m1_onboarding/
│   ├── m2_funds/
│   ├── m3_market_data/
│   ├── m4_order_entry/
│   ├── m5_order_management/
│   ├── m6_ui_layout/
│   ├── m7_interaction_resilience/
│   ├── m8_account_settings/
│   └── m9_sdk_testing/
├── aiqa/
│   ├── cli.py                   # Main CLI application
│   └── src/
│       ├── discovery/           # Deterministic source and contract extraction
│       ├── knowledge/           # Canonical models, knowledge graph, risk engine
│       ├── agents/              # 8 perspective testing agents
│       ├── generation/          # Test generator, 9 mutation operators, scenarios
│       ├── execution/           # GoDark exchange simulation & deterministic runners
│       ├── evidence/            # Collector, normalizer, and artifact store
│       ├── evaluation/          # QA judge, evolution loop, coverage analyzer
│       └── orchestration/       # QA orchestrator
├── tests/
│   └── test_aiqa_system.py      # Full unit & integration test suite
├── artifacts/                   # Execution runs and defect reproduction files
└── reports/                     # Executive markdown and JSON reports
```
