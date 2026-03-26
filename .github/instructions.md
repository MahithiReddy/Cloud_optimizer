# Agentic Green Cloud Optimizer on AWS

An autonomous AI agent that continuously monitors AWS infrastructure and optimizes for cost and energy efficiency while maintaining performance.

## Overview

This project implements an AI-powered system that acts as a "junior cloud engineer that never sleeps." The agent follows an OODA (Observe, Orient, Decide, Act) loop to continuously optimize AWS resources.

## Features

- **Observe**: Monitors CloudWatch metrics, cost data, and infrastructure state
- **Think**: Uses LLM reasoning to identify optimization opportunities
- **Plan**: Generates action plans for cost and energy reduction
- **Act**: Executes optimizations via AWS APIs
- **Verify**: Checks performance impact and rolls back if needed
- **Learn**: Stores outcomes for improved future decisions

## Installation

1. Clone the repository
2. Install dependencies: `pip install -r requirements.txt`
3. Configure AWS credentials
4. Run the agent: `python -m src.main`

## x] Ensure Documentation is Complete
	<!-- README.md and copilot-instructions.md updated with project info. HTML comments removed.
## Architecture

The agent is composed of modular components:
- `observer.py`: Data collection
- `thinker.py`: AI reasoning
- `planner.py`: Action planning
- `actor.py`: Action execution
- `verifier.py`: Result verification
- `learner.py`: Learning from outcomes

## Safety

The agent includes verification steps to ensure performance is maintained and can rollback changes if degradation is detected.

- Work through each checklist item systematically.
- Keep communication concise and focused.
- Follow development best practices.