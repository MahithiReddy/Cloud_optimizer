"""
Learner Module

Stores outcomes in memory for future decisions and provides feedback to improve observations.
"""

import logging
import json
import os
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

class Learner:
    """Learns from action outcomes and provides feedback for optimization."""

    def __init__(self, knowledge_file: str = "knowledge_base.json"):
        """Initialize the learner with persistent storage."""
        self.knowledge_file = knowledge_file
        self.knowledge_base = self._load_knowledge()
        self.success_patterns = {}
        self.failure_patterns = {}

    def learn(self, verification_results: Dict[str, Any]):
        """Store learning from verification results."""
        logger.info("Learning from verification results")

        # Store the complete verification result
        outcome = {
            'timestamp': datetime.utcnow().isoformat(),
            'results': verification_results
        }
        self.knowledge_base.append(outcome)

        # Extract patterns for future decisions
        self._extract_patterns(verification_results)

        # Save to persistent storage
        self._save_knowledge()

        logger.info(f"Learned from {len(verification_results.get('actions_verified', []))} actions")

    def get_feedback(self, current_observations: Dict[str, Any]) -> Dict[str, Any]:
        """Provide feedback based on past learning to improve future observations."""
        feedback = {
            'suggested_metrics': [],
            'risk_adjustments': {},
            'optimization_hints': []
        }

        # Analyze success patterns
        if self.success_patterns:
            # Suggest focusing on metrics that led to successful optimizations
            successful_actions = [k for k, v in self.success_patterns.items() if v > 0]
            feedback['suggested_metrics'] = successful_actions

        # Analyze failure patterns
        if self.failure_patterns:
            # Suggest avoiding patterns that led to failures
            failed_actions = [k for k, v in self.failure_patterns.items() if v > 0]
            feedback['optimization_hints'] = [f"Avoid {action} based on past failures" for action in failed_actions]

        return feedback

    def get_success_rate(self, action_type: str) -> float:
        """Get success rate for a specific action type."""
        total_attempts = self.success_patterns.get(action_type, 0) + self.failure_patterns.get(action_type, 0)
        if total_attempts == 0:
            return 0.0
        return self.success_patterns.get(action_type, 0) / total_attempts

    def _extract_patterns(self, verification_results: Dict[str, Any]):
        """Extract success and failure patterns from verification results."""
        for action_result in verification_results.get('actions_verified', []):
            action_type = action_result.get('action', {}).get('type', 'unknown')
            status = action_result.get('status', 'unknown')

            if status in ['improved', 'successful', 'completed']:
                self.success_patterns[action_type] = self.success_patterns.get(action_type, 0) + 1
            elif status in ['failed', 'degraded', 'rollback']:
                self.failure_patterns[action_type] = self.failure_patterns.get(action_type, 0) + 1

    def _load_knowledge(self) -> List[Dict[str, Any]]:
        """Load knowledge base from file."""
        if os.path.exists(self.knowledge_file):
            try:
                with open(self.knowledge_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not load knowledge base: {e}")
                return []
        return []

    def _save_knowledge(self):
        """Save knowledge base to file."""
        try:
            # Convert datetime objects to ISO strings for JSON serialization
            def convert_datetimes(obj):
                if isinstance(obj, dict):
                    return {k: convert_datetimes(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [convert_datetimes(item) for item in obj]
                elif hasattr(obj, 'isoformat'):  # datetime objects
                    return obj.isoformat()
                return obj
            
            knowledge_to_save = convert_datetimes(self.knowledge_base)
            
            with open(self.knowledge_file, 'w') as f:
                json.dump(knowledge_to_save, f, indent=2)
        except IOError as e:
            logger.error(f"Could not save knowledge base: {e}")

    def get_statistics(self) -> Dict[str, Any]:
        """Get learning statistics."""
        return {
            'total_learnings': len(self.knowledge_base),
            'success_patterns': self.success_patterns,
            'failure_patterns': self.failure_patterns,
            'action_success_rates': {
                action: self.get_success_rate(action)
                for action in set(list(self.success_patterns.keys()) + list(self.failure_patterns.keys()))
            }
        }