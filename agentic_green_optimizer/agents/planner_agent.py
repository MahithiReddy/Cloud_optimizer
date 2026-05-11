"""
PLANNER AGENT - Create Action Plans

Inputs: Insights from Thinker
Prompt: "Create safe, executable action plan"
History: Previous plans and outcomes
Output: Ordered action plan with risk assessment
"""

import json
import logging
from typing import Dict, Any
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain.memory import ConversationBufferMemory
from .base_agent import get_llm, extract_json_from_response

logger = logging.getLogger(__name__)


class PlannerAgent:
    """Converts insights into executable optimized action plans."""
    
    def __init__(self):
        """Initialize planner agent."""
        self.llm = get_llm()
        self.memory = ConversationBufferMemory(memory_key="history", return_messages=True)
    
    def plan(self, insights: Dict[str, Any]) -> Dict[str, Any]:
        """
        Convert insights into executable plan.
        
        Args:
            insights: Dictionary with insights from ThinkerAgent
            
        Returns:
            Dictionary with action plan
        """
        logger.info("=" * 60)
        logger.info("PLANNER AGENT - START")
        logger.info("=" * 60)
        
        # PROMPT
        system_prompt = """You are an infrastructure planning expert. Given optimization insights, create a safe execution plan:
1. Order actions by risk level (safe first, risky last)
2. Group related actions
3. Estimate total cost savings
4. Prepare rollback procedures

Return a JSON object with: actions, total_savings, overall_risk, execution_order, rollback_plan"""
        
        user_prompt = f"""Create an action plan from these insights:
{json.dumps(insights['insights'], indent=2)}

Plan the execution in safe order. Return JSON format."""
        
        # LLM CALL
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        plan_text = response.content
        
        # POST-PROCESS
        plan = extract_json_from_response(plan_text)
        if not plan or 'actions' not in plan:
            plan = {'actions': insights['insights']}
        
        # HISTORY
        self.memory.chat_memory.add_user_message(user_prompt)
        self.memory.chat_memory.add_ai_message(plan_text)
        
        # OUTPUT
        result = {
            'source': 'planner_agent',
            'timestamp': datetime.utcnow().isoformat(),
            'actions': plan.get('actions', []),
            'total_estimated_savings': plan.get('total_savings', 0),
            'overall_risk': plan.get('overall_risk', 'medium'),
            'rollback_plan': plan.get('rollback_plan', [])
        }
        
        logger.info(f"Planned {len(result['actions'])} actions")
        logger.info("=" * 60)
        logger.info("PLANNER AGENT - END")
        logger.info("=" * 60)
        return result
