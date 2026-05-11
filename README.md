# Agentic Green Cloud Optimizer - LangChain Version 2.0

An autonomous AI agent system using **LangChain** that continuously monitors AWS infrastructure and optimizes for **cost**, **performance**, and **energy efficiency** with minimal code and maximum LLM intelligence.

## Architecture

### LangChain Agent Framework

Six specialized agents working in sequence, each powered by LLM prompts:

```
┌──────────────────────────────────────────────────────────┐
│           ORCHESTRATOR (main.py)                          │
│    Coordinates all agents in optimization cycle          │
└──────────────────────────────────────────────────────────┘
          ↓
┌──────────────────────────────────────────────────────────┐
│ OBSERVER AGENT                                           │
│ • Inputs: Trigger signal                                 │
│ • LLM Prompt: "Gather all infrastructure data"          │
│ • Tools: get_infrastructure_state, get_metrics,         │
│          get_costs, estimate_carbon_footprint           │
│ • Output: Current infrastructure state report           │
└──────────────────────────────────────────────────────────┘
          ↓
┌──────────────────────────────────────────────────────────┐
│ THINKER AGENT                                            │
│ • Inputs: Observations from Observer                    │
│ • LLM Prompt: "What optimization opportunities exist?" │
│ • Tool Access: (read-only analysis)                     │
│ • Output: List of insights with recommendations         │
└──────────────────────────────────────────────────────────┘
          ↓
┌──────────────────────────────────────────────────────────┐
│ PLANNER AGENT                                            │
│ • Inputs: Insights from Thinker                         │
│ • LLM Prompt: "Create safe, executable action plan"     │
│ • Tool Access: (planning analysis)                      │
│ • Output: Ordered action plan with risk assessment      │
└──────────────────────────────────────────────────────────┘
          ↓
┌──────────────────────────────────────────────────────────┐
│ ACTOR AGENT                                              │
│ • Inputs: Action plan from Planner                      │
│ • LLM Prompt: "Execute actions using tools"             │
│ • Tools: @tool functions (resize_instance,              │
│          adjust_autoscaling_group, terminate_idle,      │
│          purchase_reserved_instances)                   │
│ • Output: Execution results                             │
└──────────────────────────────────────────────────────────┘
          ↓
┌──────────────────────────────────────────────────────────┐
│ VERIFIER AGENT                                           │
│ • Inputs: Execution results + pre-observations          │
│ • LLM Prompt: "Did optimization work? Check results"   │
│ • Tools: verify_instance_health, compare_metrics        │
│ • Output: Pass/Fail verdict + rollback recommendations  │
└──────────────────────────────────────────────────────────┘
          ↓
┌──────────────────────────────────────────────────────────┐
│ LEARNER AGENT                                            │
│ • Inputs: Verification results from cycle               │
│ • LLM Prompt: "What did we learn? Extract patterns"    │
│ • Storage: Persistent knowledge base (JSON)             │
│ • Output: Structured learning for future decisions      │
└──────────────────────────────────────────────────────────┘
```

## Key Improvements

### ✅ Less Code, More Prompts

- **Old approach:** 800+ lines of hard-coded optimization logic
- **New approach:** ~200 lines total codebase + LLM intelligence via prompts
- All decision-making delegated to LLM via system prompts

### ✅ LangChain Agent Framework

- Uses `langchain_core.agents.create_tool_calling_agent`
- All AWS operations wrapped in `@tool` decorator
- Automatic tool calling and result handling
- Full conversation history for context

### ✅ Real AWS Integration

All agents execute against **real AWS accounts**:
- EC2 instances, Auto Scaling Groups, ECS clusters
- CloudWatch metrics, Cost Explorer
- Real-time cost optimization
- Actual infrastructure changes with safety checks

### ✅ Minimal Coupling

Each agent is independent:
- No shared state except via LangChain memory
- Agents can be updated/modified without affecting others
- Easy to add new agents

## File Structure

```
├── src/
│   ├── main.py                 # Orchestrator (minimal, clean)
│   └── __init__.py
├── agentic_green_optimizer/
│   ├── agents.py              # 6 LangChain agents + prompts
│   ├── tools.py               # @tool decorated AWS functions
│   ├── __init__.py            # Exports
│   └── (old files removed - logic moved to LLM prompts)
├── requirements.txt           # LangChain + AWS dependencies
├── .env                       # AWS + LLM credentials
└── knowledge_base.json        # Learning storage (auto-created)
```

## Installation

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure AWS Credentials

Set in `.env`:
```
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=your_key
AWS_SECRET_ACCESS_KEY=your_secret
```

Or use IAM roles if running on EC2.

### 3. Configure LLM

**Option A: Azure OpenAI** (Recommended)
```
AZURE_OPENAI_API_KEY=your_key
AZURE_OPENAI_ENDPOINT=your_endpoint
AZURE_OPENAI_DEPLOYMENT_NAME=gpt-4
```

**Option B: OpenAI**
```
OPENAI_API_KEY=your_key
```

## Usage

### Run One Optimization Cycle

```bash
# Simulation mode (fake data, no AWS changes)
python -m src.main --simulation --once

# Real AWS mode
python -m src.main --once
```

### Run Continuous Optimization

```bash
# Default: Check every 5 minutes
python -m src.main

# Custom interval (30 minutes)
python -m src.main --interval 1800
```

## How It Works

### One Complete Cycle:

1. **OBSERVER**: Gathers EC2 instances, metrics, costs, carbon footprint
2. **THINKER**: LLM analyzes and finds optimization opportunities
3. **PLANNER**: LLM creates safe action plan, ordered by risk
4. **ACTOR**: LLM executes actions using AWS tools
5. **VERIFIER**: LLM checks if optimization worked
6. **LEARNER**: LLM extracts learning, stores in knowledge base

### Agent Prompts Drive Decisions

Instead of 200 lines of if/else logic:

```python
# Old approach
if cpu_util < 10 and instance_type == 't3.xlarge':
    new_type = 't3.medium'
    estimated_savings = 45
    # ... 50 more lines

# New approach
prompt = """Given metrics showing CPU at 5%, recommend downsizing.
Return: {type: resize, target: i-xxx, new_type: t3.medium, savings: 45}"""
response = llm.invoke(prompt)  # LLM decides based on best practices
```

## Features

###  Implemented

- [x] LangChain agent orchestration
- [x] Real AWS integration (EC2, CloudWatch, Cost Explorer)
- [x] 10 AWS tools wrapped in @tool decorator
- [x] Cost optimization (resize, terminate, Reserved Instances)
- [x] Performance optimization (scaling, metrics analysis)
- [x] Carbon footprint tracking
- [x] Automatic rollback on degradation
- [x] Knowledge base learning
- [x] Simulation mode for testing
- [x] Comprehensive logging

###  Roadmap

- [ ] Multi-region optimization
- [ ] Custom metrics integration
- [ ] Slack/Email notifications
- [ ] Web dashboard
- [ ] Tag-based filtering
- [ ] Advanced cost forecasting

## Configuration

All settings in `.env`:

| Setting | Default | Purpose |
|---------|---------|---------|
| `SIMULATION_MODE` | false | Use fake data instead of AWS |
| `AWS_REGION` | us-east-1 | AWS region for agents |
| `OPTIMIZATION_INTERVAL_SECONDS` | 300 | Time between cycles |
| `LLM_TEMPERATURE` | 0.3 | LLM creativity (lower = more deterministic) |
| `LOG_LEVEL` | INFO | Logging verbosity |

## Troubleshooting

### LLM Connection Issues

```
Error: OpenAI API key not found
```

→ Set `AZURE_OPENAI_API_KEY` or `OPENAI_API_KEY` in `.env`

### AWS Authentication Issues

```
Error: Unable to connect to AWS
```

→ Verify `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` have EC2, CloudWatch, Cost Explorer permissions

### No Optimization Insights Generated

→ Check infrastructure has underutilized resources (CPU < 10% or > 80%)

## Architecture Philosophy

**Prompt-Driven vs. Code-Driven:**

| Aspect | Old | New |
|--------|-----|-----|
| Optimization logic | Hard-coded in Python | LLM-driven via prompts |
| Adding new optimization | Modify code + test | Update system prompt |
| Decision making | Rule-based | LLM intelligence |
| Adaptation | Requires redeployment | Prompt update (hot-swap) |
| Lines of code | 1500+ | ~400 |
| Maintenance | High (complex logic) | Low (LLM handles it) |

## Monitoring

### Real-time Logs

```bash
tail -f optimization.log
```

### Knowledge Base

```bash
cat knowledge_base.json | jq . | less
```

View all past optimization cycles and what the system learned.

## API Reference

### Tools Available to Agents

#### Observer Tools
- `get_infrastructure_state()` → Dict of instances, ASGs, clusters
- `get_metrics(instance_ids)` → CPU, memory, disk metrics
- `get_costs(days)` → Cost breakdown by service
- `estimate_carbon_footprint(region)` → kg CO2 estimate

#### Actor Tools
- `resize_instance(instance_id, new_type)` → Downsize/upsize
- `adjust_autoscaling_group(asg_name, ...)` → Scale capacity
- `terminate_idle_instance(instance_id)` → Remove unused
- `purchase_reserved_instances(type, count, term)` → Buy RIs

#### Verifier Tools
- `verify_instance_health(instance_id)` → Health checks
- `compare_metrics(instance_id, metric_type)` → Before/after comparison

## Contributing

To modify agent behavior:

1. Edit the system prompt in the agent class (e.g., `Thinker.think()`)
2. Test with `--simulation --once`
3. Deploy to real AWS with confidence - fewer code changes = fewer bugs

## License

Open source - modify and extend as needed.

---

**Built with LangChain + AWS for autonomous cloud optimization**
| **actor.py** | Executes optimization actions | Actions | Action results with status |
| **verifier.py** | Verifies action impact, initiates rollback if needed | Actions + metrics | Verification results |
| **learner.py** | Stores knowledge for continuous improvement | Verification results | Knowledge base (JSON) |
| **visualizer.py** | Generates reports and visualizations | Results | HTML reports |
| **agent.py** | Orchestrates the complete cycle | - | Coordinates all modules |

---

## Features

###  Phase 1 (Demo - Synthetic Data)
- **Multi-objective optimization:** Cost reduction, performance maintenance, carbon footprint tracking
- **Synthetic data generation:** CPU, GPU, memory, network, cost, energy, carbon emissions
- **FastAPI backend:** REST endpoints for metrics, actions, logs, dashboard data
- **Streamlit dashboard:** Real-time visualization of metrics and optimization results
- **Safety guardrails:** 
  - Automatic verification of action impact
  - Rollback mechanism if performance degrades
  - Human audit logs for all actions
- **Estimated cost savings:** Hardcoded savings values based on optimization type (Phase 1 demo)
- **Modular architecture:** Easy to swap components or extend functionality
- **Unit tests:** Basic test coverage for core modules

###  Phase 2 (Planned - Real AWS)
- Real AWS integration via boto3
- CloudWatch metrics collection
- AWS Cost Explorer for actual cost data
- EC2/Auto Scaling/ECS action execution
- Real performance verification

---

## Installation

### Prerequisites
- **Python 3.9+**
- **pip** or **conda**

### Setup

1. **Clone repository:**
   ```bash
   git clone https://github.com/yourusername/agentic-green-cloud-optimizer.git
   cd agentic-green-cloud-optimizer
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **(Optional) Configure environment:**
   ```bash
   cp .env.example .env
   # Edit .env for Phase 2 AWS configuration (AWS_REGION, AWS_PROFILE, etc.)
   ```

---

## Quick Start

### Run Demo (Phase 1)

#### 1. Start FastAPI backend:
```bash
python api.py
# Or: python -m src.main
```

Server runs on `http://localhost:8000`

#### 2. Start Streamlit dashboard (in new terminal):
```bash
streamlit run dashboard/app.py
```

Dashboard opens at `http://localhost:8501`

#### 3. Trigger optimization cycles:
- Click **"Run Optimization Cycle Now"** button in dashboard sidebar
- Or use API: `curl -X POST http://localhost:8000/cycle`

#### 4. View results:
- **Metrics:** CPU, GPU, memory, network I/O
- **Cost:** Estimated daily costs and savings
- **Actions:** Optimization recommendations and status
- **Audit logs:** All agent decisions and outcomes

---

## API Endpoints

### Dashboard Data
- **GET** `/dashboard/data` - All dashboard metrics and actions
- **GET** `/metrics` - Historical metrics
- **GET** `/actions` - Optimization actions history
- **GET** `/logs` - Audit logs

### Optimization
- **POST** `/cycle` - Manually trigger optimization cycle
- **GET** `/stream/metrics` - Server-sent events for real-time metrics
- **GET** `/stream/actions` - Real-time action updates

### Health
- **GET** `/` - API status

---

## Configuration

### Savings Estimates (Phase 1)

Hardcoded in `thinker.py` based on optimization type:

```python
CPU Utilization (typical scenarios):
  - < 20% (underutilized):  $35.00/day
  - 20-40% (moderate):      $25.00/day
  - > 40% (well-utilized):  $15.00/day

Total Daily Costs:
  - > $100 (large fleet):   $75.00/day (spot instances)
  - $50-100 (medium fleet): $30.00/day (storage optimization)
  - < $50 (small fleet):    $12.00/day (consolidation)

Carbon Footprint:
  - > 75kg CO2 (high):      $20.00/day
  - 50-75kg (medium):       $18.00/day
  - < 50kg (low):           $5.00/day
```

**Note:** Phase 1 uses hardcoded estimates to demonstrate the agent flow. Phase 2 will use real AWS Cost Explorer data for accurate savings prediction.

### Environment Variables

Create `.env` file:
```
# Phase 1 (Demo)
SIMULATION=true
ENVIRONMENT=demo

# Phase 2 (AWS Integration - optional)
AWS_REGION=us-east-1
AWS_PROFILE=default
```

---

## Project Structure

```
agentic-green-cloud-optimizer/
├── agentic_green_optimizer/
│   ├── __init__.py
│   ├── agent.py              # Main OODA loop orchestrator
│   ├── observer.py           # Data collection module
│   ├── thinker.py            # Heuristic analysis + insights
│   ├── planner.py            # Action planning with risk assessment
│   ├── actor.py              # Action execution
│   ├── verifier.py           # Result verification & rollback
│   ├── learner.py            # Knowledge base management
│   └── visualizer.py         # Report generation
├── dashboard/
│   ├── app.py                # Streamlit frontend
│   └── __pycache__/
├── tests/
│   ├── test_agent.py         # Agent module tests
│   └── __pycache__/
├── src/
│   ├── __init__.py
│   └── main.py               # FastAPI entry point
├── api.py                    # FastAPI application
├── test_app.py               # Unit tests
├── requirements.txt          # Python dependencies
├── pyproject.toml            # Project configuration
├── README.md                 # This file
└── .gitignore
```

---

## Usage Examples

### Example 1: Run Full Demo Cycle

```python
import asyncio
from agentic_green_optimizer.agent import Agent

async def demo():
    agent = Agent(simulation=True)
    
    # Run one complete optimization cycle
    await agent.run_cycle()
    
    # Check results
    print(f"Actions taken: {len(agent.last_actions_taken)}")

asyncio.run(demo())
```

### Example 2: Get Observations

```python
from agentic_green_optimizer.observer import Observer

observer = Observer(simulation=True)
observations = observer.observe()

print(f"CPU Utilization: {observations['metrics']['cpu_util']['average']:.1f}%")
print(f"Daily Costs: ${sum(observations['costs'].values()):.2f}")
print(f"Carbon Footprint: {observations['carbon']['estimated_co2_kg']:.1f}kg CO2")
```

### Example 3: Get Optimization Insights

```python
from agentic_green_optimizer.thinker import Thinker
from agentic_green_optimizer.observer import Observer

observer = Observer(simulation=True)
thinker = Thinker(simulation=True)

observations = observer.observe()
insights = thinker.think(observations)

for insight in insights:
    print(f"{insight['type']}: ${insight['expected_savings']:.2f} savings")
```

---

## Safety Features

### Verification & Rollback
- Each action is verified against metrics
- If performance degrades > threshold, automatic rollback triggers
- All rollback decisions are logged

### Audit Trail
- Every action, decision, and outcome is logged
- Logs accessible via `/logs` API endpoint
- Streamlit dashboard displays audit trail

### Human Override
- Dashboard allows manual intervention
- Actions can be deferred or skipped
- Risk level displayed for each action (low/medium/high)

---

## Testing

### Run Unit Tests
```bash
pytest test_app.py -v
pytest tests/test_agent.py -v
pytest -v
```

### Expected Test Output
```
test_app.py::test_imports PASSED
test_app.py::test_simulation_cycle PASSED
tests/test_agent.py::... PASSED
```

---

## Phase 2 Migration Plan

To upgrade to real AWS:

1. **Replace Observer simulation:**
   ```python
   def observe(self):
       if not self.simulation:
           # Use real AWS APIs (boto3)
           return self._get_real_aws_data()
       else:
           return self._simulate_observations()
   ```

2. **Enhance Thinker with cost analysis:**
   ```python
   def get_expected_savings(self, optimization_type):
       # Phase 1: return SAVINGS_ESTIMATE[optimization_type]
       # Phase 2: Calculate from real cost explorer data
       cost_before = self.get_actual_cost(before=True)
       cost_after = self.predict_cost(after_optimization=True)
       return cost_before - cost_after
   ```

3. **Enable real action execution in Actor:**
   - Uncomment boto3 clients in `actor.py`
   - Real `resize_instance()`, `modify_asg()`, etc.

4. **Update configuration:**
   - Set `SIMULATION=false` in `.env`
   - Configure AWS credentials

---

## Troubleshooting

### Dashboard shows $0.00 savings
- Ensure optimization cycle has run (click "Run Optimization Cycle Now")
- Check `/dashboard/data` API response

### API connection refused
- Verify FastAPI is running: `python api.py`
- Check port 8000 is not in use

### Streamlit connection error
- Restart Streamlit: `Ctrl+C` then `streamlit run dashboard/app.py`
- Clear cache: `streamlit cache clear`

---

## Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m 'Add feature'`
4. Push: `git push origin feature/my-feature`
5. Open Pull Request

---

## License

MIT License - see LICENSE file for details

---

## Roadmap

- [x] Phase 1: Synthetic data demo
- [x] FastAPI backend
- [x] Streamlit dashboard
- [x] Modular architecture
- [x] Safety guardrails
- [ ] Phase 2: Real AWS integration
- [ ] LLM-based optimization reasoning
- [ ] Advanced charting and analytics
- [ ] Machine learning for pattern recognition
- [ ] Multi-account AWS support

---

## Support & Contact

- **Issues:** GitHub Issues
- **Discussions:** GitHub Discussions
- **Email:** your-email@example.com

---

## Acknowledgments

- AWS documentation and best practices
- Open source community (FastAPI, Streamlit, pytest)

**Last Updated:** March 2025