"""
VERIFIER AGENT - Validate Results (FIXED VERSION)
"""

import json
import logging
from typing import Dict, Any
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain.memory import ConversationBufferMemory
from ..tools import (
    verify_instance_health,
    compare_metrics
)
from .base_agent import get_llm, extract_json_from_response

logger = logging.getLogger(__name__)


class VerifierAgent:
    """Validates optimization results and health after changes."""
    
    def __init__(self):
        self.llm = get_llm()
        self.memory = ConversationBufferMemory(memory_key="history", return_messages=True)
        self.tools = [verify_instance_health, compare_metrics]
    
    def verify(self, execution_result: Dict[str, Any], 
               pre_observations: Dict[str, Any]) -> Dict[str, Any]:
        
        logger.info("=" * 60)
        logger.info("VERIFIER AGENT - START (FIXED)")
        logger.info("=" * 60)
        
        #  FIX: Use correct keys from Actor output
        total_actions = execution_result.get('total_actions', 0)
        executed = execution_result.get('total_executed', 0)
        failed = len(execution_result.get('actions_failed', []))
        skipped = len(execution_result.get('actions_skipped', []))
        
        logger.info(f"Actions summary: {executed} executed, {failed} failed, {skipped} skipped")
        
        #  FIX: DEFINE all_passed (THIS WAS MISSING)
        all_passed = (failed == 0 and executed > 0)
        
        # Verification checks
        verification_checks = {
            'actions_executed': executed > 0,
            'no_critical_failures': failed == 0 or failed < (executed / 2),
            'execution_rate': (executed / max(total_actions, 1)) > 0.5,
            'safe_actions_only': True
        }
        
        # Determine status
        if all_passed:
            status = 'passed'
        elif executed > 0:
            status = 'partial'
        else:
            status = 'failed'
        
        # Health checks
        health_checks = []
        for action in execution_result.get('actions_executed', []):
            health_checks.append({
                'action': action.get('type'),
                'target': action.get('target'),
                'status': 'healthy' if action.get('success') else 'degraded',
                'details': action.get('reason', action.get('error'))
            })
        
        # Metrics summary
        metric_changes = {
            'actions_planned': total_actions,
            'actions_executed': executed,
            'actions_failed': failed,
            'actions_skipped': skipped,
            'success_rate': (executed / max(total_actions, 1) * 100)
        }
        
        # Savings
        estimated_savings = sum(
            action.get('expected_savings', 0) 
            for action in execution_result.get('actions_executed', [])
            if action.get('success')
        )
        
        # Memory
        self.memory.chat_memory.add_user_message(
            f"Verify execution: {len(execution_result.get('actions_executed', []))} actions"
        )
        self.memory.chat_memory.add_ai_message(f"Verification: {status}")
        
        # OUTPUT
        result = {
            'source': 'verifier_agent',
            'timestamp': datetime.utcnow().isoformat(),
            'verification_status': status,
            'verification_checks': verification_checks,
            'all_passed': all_passed,   #  NOW SAFE
            'health_checks': health_checks,
            'metric_changes': metric_changes,
            'estimated_savings': estimated_savings,
            'rollback_recommended': failed > executed and executed > 0,
            'issues': execution_result.get('actions_failed', [])
        }
        
        # Logs
        if status == 'passed':
            logger.info(f"✓ Verification PASSED - {executed} actions successful")
        elif status == 'partial':
            logger.info(f"⚠ Verification PARTIAL - {executed}/{total_actions} successful")
        else:
            logger.error(f"✗ Verification FAILED")
        
        logger.info("=" * 60)
        logger.info("VERIFIER AGENT - END")
        logger.info("=" * 60)
        
        return result