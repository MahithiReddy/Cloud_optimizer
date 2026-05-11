"""
LEARNER AGENT - Extract Knowledge

Inputs: Verification results
Prompt: "What did we learn? What patterns emerged?"
History: All past cycles and outcomes
Output: Structured knowledge for future decisions
"""

import json
import logging
from typing import Dict, Any, List
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain.memory import ConversationBufferMemory
from .base_agent import get_llm, extract_json_from_response

logger = logging.getLogger(__name__)


class LearnerAgent:
    """Learns from optimization cycles and extracts knowledge."""
    
    def __init__(self, knowledge_file: str = "knowledge_base.json"):
        """
        Initialize learner agent.
        
        Args:
            knowledge_file: File to store learning data
        """
        self.llm = get_llm()
        self.memory = ConversationBufferMemory(memory_key="history", return_messages=True)
        self.knowledge_file = knowledge_file
        self.knowledge = self._load_knowledge()
    
    def learn(self, verification_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract and store learning from cycle results.
        
        Args:
            verification_result: Results from VerifierAgent
            
        Returns:
            Dictionary with learning extraction
        """
        logger.info("=" * 60)
        logger.info("LEARNER AGENT - START")
        logger.info("=" * 60)
        
        # PROMPT
        system_prompt = """You are a learning specialist. Extract knowledge from this cycle:
1. What worked well?
2. What didn't work?
3. What patterns do you see?
4. What should we do differently next time?

Return JSON: {successes: [...], failures: [...], patterns: [...], recommendations: [...]}"""
        
        verification_text = json.dumps(verification_result, indent=2)
        
        user_prompt = f"""Learn from this cycle's results:
{verification_text}

Extract structured knowledge. What should we remember for future optimizations?"""
        
        # LLM CALL
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        learning_text = response.content
        
        # POST-PROCESS
        learning = extract_json_from_response(learning_text)
        if not learning:
            learning = {'raw': learning_text}
        
        # HISTORY
        self.memory.chat_memory.add_user_message(user_prompt)
        self.memory.chat_memory.add_ai_message(learning_text)
        
        # Store in knowledge base
        self.knowledge.append({
            'timestamp': datetime.utcnow().isoformat(),
            'cycle_result': verification_result,
            'learning': learning
        })
        self._save_knowledge()
        
        # OUTPUT
        result = {
            'source': 'learner_agent',
            'timestamp': datetime.utcnow().isoformat(),
            'learning': learning,
            'knowledge_entries': len(self.knowledge)
        }
        
        logger.info(f"Stored cycle learning ({len(self.knowledge)} total entries)")
        logger.info("=" * 60)
        logger.info("LEARNER AGENT - END")
        logger.info("=" * 60)
        return result
    
    def _load_knowledge(self) -> List[Dict[str, Any]]:
        """Load knowledge base from file."""
        try:
            with open(self.knowledge_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            return []
    
    def _save_knowledge(self):
        """Save knowledge base to file."""
        with open(self.knowledge_file, 'w') as f:
            json.dump(self.knowledge, f, indent=2)
