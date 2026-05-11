"""
OBSERVER AGENT - Gather Infrastructure Data

Inputs: Trigger signal
Prompt: "Get all infrastructure, metrics, costs, and carbon data"
History: Previous observations for trend analysis
Output: Comprehensive infrastructure report
"""

import json
import logging
from typing import Dict, Any
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain.memory import ConversationBufferMemory
from ..tools import (
    get_infrastructure_state,
    get_metrics,
    get_costs,
    estimate_carbon_footprint
)
from .base_agent import get_llm, extract_json_from_response

logger = logging.getLogger(__name__)


class ObserverAgent:
    """Gathers infrastructure data and performs analysis."""
    
    def __init__(self):
        """Initialize observer agent."""
        self.llm = get_llm()
        self.memory = ConversationBufferMemory(memory_key="history", return_messages=True)
        self.tools = [get_infrastructure_state, get_metrics, get_costs, estimate_carbon_footprint]
    
    def analyze(self) -> Dict[str, Any]:
        """
        Observe infrastructure and generate analysis.
        
        Returns:
            Dictionary with comprehensive infrastructure observation
        """
        logger.info("=" * 60)
        logger.info("OBSERVER AGENT - START")
        logger.info("=" * 60)
        
        # INPUT: Gather raw data
        infra_state = get_infrastructure_state.invoke({})
        metrics = get_metrics.invoke({})
        costs = get_costs.invoke({})
        carbon = estimate_carbon_footprint.invoke({})
        
        # PROMPT: Build LLM prompt
        system_prompt = """You are an infrastructure observer. Your job is to:
1. Analyze the provided infrastructure data
2. Identify patterns and trends
3. Flag any concerning metrics
4. Summarize the current state in a structured format

Return a JSON object with: summary, metrics_analysis, cost_analysis, concerns, timestamp"""
        
        user_prompt = f"""Analyze this infrastructure snapshot:

Infrastructure State:
{json.dumps(infra_state, indent=2)}

Metrics:
{json.dumps(metrics, indent=2)}

Costs (last 7 days):
{json.dumps(costs, indent=2)}

Carbon Footprint:
{json.dumps(carbon, indent=2)}

Provide a detailed analysis in JSON format."""
        
        # LLM CALL: Get analysis
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        analysis_text = response.content
        
        # POST-PROCESS: Extract JSON from response
        analysis = extract_json_from_response(analysis_text)
        if not analysis:
            analysis = {'raw_analysis': analysis_text}
        
        # HISTORY: Store in memory
        self.memory.chat_memory.add_user_message(user_prompt)
        self.memory.chat_memory.add_ai_message(analysis_text)
        
        # OUTPUT: Return comprehensive observation
        observation = {
            'source': 'observer_agent',
            'timestamp': datetime.utcnow().isoformat(),
            'infrastructure': infra_state,
            'metrics': metrics,
            'costs': costs,
            'carbon': carbon,
            'analysis': analysis
        }
        
        logger.info("=" * 60)
        logger.info("OBSERVER AGENT - END")
        logger.info("=" * 60)
        return observation
