"""
THINKER AGENT - FULL AUTONOMOUS VERSION (FINAL)
"""

import json
import logging
import os
import time
from typing import Dict, Any
from datetime import datetime
from langchain_core.messages import SystemMessage, HumanMessage
from langchain.memory import ConversationBufferMemory
from .base_agent import get_llm, extract_json_array_from_response

logger = logging.getLogger(__name__)

#  COOLDOWN SETTINGS - Prevent flip-flop oscillation
COOLDOWN_SECONDS = 300  # 5 minutes between STOP and START actions
MEMORY_FILE = os.path.join(os.getcwd(), "state_memory.json")


class ThinkerAgent:
    """Analyzes observations and generates optimization insights."""

    def __init__(self):
        self.llm = get_llm()
        self.memory = ConversationBufferMemory(memory_key="history", return_messages=True)
        self.action_memory = self._load_action_memory()
    
    def _load_action_memory(self) -> Dict[str, Any]:
        """Load action history from state_memory.json to prevent oscillation."""
        try:
            if os.path.exists(MEMORY_FILE):
                with open(MEMORY_FILE, 'r') as f:
                    data = json.load(f)
                    logger.info(f"✓ Loaded action memory ({len(data.get('actions', {}))} entries)")
                    return data
        except Exception as e:
            logger.warning(f"Could not load memory: {e}")
        
        return {"version": 1, "last_updated": datetime.utcnow().isoformat(), "actions": {}}
    
    def _is_in_cooldown(self, instance_id: str, action_type: str) -> bool:
        """
        Check if instance is in cooldown (recently had opposite action).
        
        Prevents: STOP → START → STOP cycle
        Example: If stopped 2 minutes ago, don't START yet (cooldown = 5 min)
        """
        actions = self.action_memory.get('actions', {})
        
        if instance_id not in actions:
            return False
        
        last_action = actions[instance_id]
        last_timestamp = last_action.get('timestamp', 0)
        last_action_type = last_action.get('action', '')
        
        # Calculate time since last action
        time_since_action = time.time() - last_timestamp
        
        #  COOLDOWN LOGIC: Opposite actions in short time = oscillation risk
        opposite_actions = {
            'stop': 'start',
            'start': 'stop'
        }
        
        if last_action_type == opposite_actions.get(action_type):
            if time_since_action < COOLDOWN_SECONDS:
                logger.warning(
                    f"⏸️  COOLDOWN: Instance {instance_id} had {last_action_type} "
                    f"{int(time_since_action)}s ago (cooldown: {COOLDOWN_SECONDS}s)"
                )
                return True
        
        return False

    def think(self, observation: Dict[str, Any]) -> Dict[str, Any]:

        logger.info("=" * 60)
        logger.info("THINKER AGENT - START (FINAL AUTONOMOUS)")
        logger.info("=" * 60)

        #  RELOAD MEMORY AT START OF EACH CYCLE (critical for cooldown)
        self.action_memory = self._load_action_memory()

        infra = observation.get('infrastructure', {})
        metrics = observation.get('metrics', {})

        insights = []

        #  STEP 1: HANDLE STOPPED INSTANCES (WITH COOLDOWN CHECK)
        for inst in infra.get("instances", []):
            instance_id = inst.get("instance_id")
            state = inst.get("state", "unknown")

            if state == "stopped":
                #  CHECK COOLDOWN: Don't auto-start if recently stopped
                if self._is_in_cooldown(instance_id, 'start'):
                    logger.info(f"\n  Instance: {instance_id}")
                    logger.info("    State: stopped (in cooldown - skip start)")
                    continue
                
                #  SMARTER LOGIC: Only suggest start if instance is tagged for monitoring
                # Otherwise respect intentional shutdown state
                logger.info(f"\n  Instance: {instance_id}")
                logger.info("    State: stopped → respecting intentional shutdown")
                logger.info("    Action: NONE (let it stay stopped)")
                continue

        #  STEP 2: HANDLE RUNNING INSTANCES (EXISTING LOGIC)
        for instance_id, metric_data in metrics.items():

            if not isinstance(metric_data, dict) or 'error' in str(metric_data):
                continue

            cpu_avg = metric_data.get('cpu_average', 0)
            cpu_max = metric_data.get('cpu_max', 0)
            cpu_min = metric_data.get('cpu_min', 100)
            data_points = metric_data.get('data_points', 0)

            # Find instance
            instance_type = 'unknown'
            instance_state = 'running'

            for inst in infra.get('instances', []):
                if inst.get('instance_id') == instance_id:
                    instance_type = inst.get('instance_type', 'unknown')
                    instance_state = inst.get('state', 'running')
                    break

            # Skip if not running
            if instance_state != "running":
                continue

            logger.info(f"\n  Instance: {instance_id}")
            logger.info(f"    Type: {instance_type}")
            logger.info(f"    CPU: avg={cpu_avg:.1f}%, max={cpu_max:.1f}%, min={cpu_min:.1f}%")

            # =========================
            # DECISION LOGIC
            # =========================

            if data_points == 0:
                insight = {
                    'type': 'wait_for_metrics',
                    'target': instance_id,
                    'reason': 'No CloudWatch metrics yet',
                    'risk_level': 'info',
                    'expected_savings': 0,
                    'confidence': 0.5,
                    'action': 'wait'
                }
                logger.info("    Action: WAIT")

            elif cpu_avg < 5.0:

                if instance_type in ['t3.micro', 't2.micro']:
                    #  CHECK COOLDOWN before STOP
                    if self._is_in_cooldown(instance_id, 'stop'):
                        logger.info("    Action: SKIP (in cooldown)")
                        continue
                    
                    insight = {
                        'type': 'stop_instance',
                        'target': instance_id,
                        'reason': f'CPU {cpu_avg:.1f}% and smallest instance',
                        'risk_level': 'low',
                        'expected_savings': 100,
                        'confidence': 0.9,
                        'action': 'stop'
                    }
                    logger.info("    Action: STOP")

                else:
                    insight = {
                        'type': 'downsize_instance',
                        'target': instance_id,
                        'reason': f'Low CPU ({cpu_avg:.1f}%)',
                        'risk_level': 'low',
                        'expected_savings': 35,
                        'confidence': 0.85,
                        'action': 'downsize'
                    }
                    logger.info("    Action: DOWNSIZE")

            elif cpu_avg < 10.0 and cpu_max < 20.0:
                insight = {
                    'type': 'consolidate_instance',
                    'target': instance_id,
                    'reason': f'Stable low CPU ({cpu_avg:.1f}%)',
                    'risk_level': 'low',
                    'expected_savings': 25,
                    'confidence': 0.8,
                    'action': 'consolidate'
                }
                logger.info("    Action: CONSOLIDATE")

            elif cpu_avg > 70.0 or cpu_max > 85.0:
                insight = {
                    'type': 'scale_up',
                    'target': instance_id,
                    'reason': f'High CPU ({cpu_avg:.1f}%)',
                    'risk_level': 'high',
                    'expected_savings': -50,
                    'confidence': 0.9,
                    'action': 'scale_up'
                }
                logger.info("    Action: SCALE UP")

            elif cpu_avg > 50.0:
                insight = {
                    'type': 'monitor',
                    'target': instance_id,
                    'reason': f'Moderate CPU ({cpu_avg:.1f}%)',
                    'risk_level': 'medium',
                    'expected_savings': 0,
                    'confidence': 0.7,
                    'action': 'monitor'
                }
                logger.info("    Action: MONITOR")

            else:
                insight = {
                    'type': 'keep_running',
                    'target': instance_id,
                    'reason': f'Normal CPU ({cpu_avg:.1f}%)',
                    'risk_level': 'low',
                    'expected_savings': 0,
                    'confidence': 0.95,
                    'action': 'none'
                }
                logger.info("    Action: KEEP")

            insights.append(insight)

        # =========================
        # SAFE LLM ENHANCEMENT
        # =========================

        try:
            messages = [
                SystemMessage(content="Improve reasoning only, DO NOT change type/target"),
                HumanMessage(content=json.dumps(insights[:5], indent=2))
            ]

            response = self.llm.invoke(messages)
            llm_output = extract_json_array_from_response(response.content)

            if llm_output:
                for i, item in enumerate(llm_output):
                    if i < len(insights):
                        insights[i]['reason'] = item.get('reason', insights[i]['reason'])

                logger.info("LLM enhancement applied")

        except Exception as e:
            logger.warning(f"LLM skipped: {e}")

        # MEMORY
        self.memory.chat_memory.add_user_message("analysis")
        self.memory.chat_memory.add_ai_message(json.dumps(insights))

        result = {
            'source': 'thinker_agent',
            'timestamp': datetime.utcnow().isoformat(),
            'insights': insights,
            'insight_count': len(insights),
            'decision_method': 'autonomous_cycle'
        }

        logger.info(f"Generated {len(insights)} insights")
        logger.info("=" * 60)
        logger.info("THINKER AGENT - END")
        logger.info("=" * 60)

        return result