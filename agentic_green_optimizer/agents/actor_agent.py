"""
ACTOR AGENT - FINAL FIXED VERSION
"""

import logging
import boto3
import json
import time
from typing import Dict, Any, List
from datetime import datetime
import os

logger = logging.getLogger(__name__)

SAFE_MODE = os.getenv('SAFE_MODE', 'true').lower() == 'true'
AUTO_EXECUTE_LOW_RISK = os.getenv('AUTO_EXECUTE_LOW_RISK', 'true').lower() == 'true'
MAX_ACTIONS_PER_CYCLE = int(os.getenv('MAX_ACTIONS_PER_CYCLE', '5'))
MEMORY_FILE = os.path.join(os.getcwd(), "state_memory.json")


class ActorAgent:
    """Executes optimization actions using AWS APIs directly."""

    def __init__(self):
        self.region = os.getenv('AWS_REGION', 'us-east-1')
        self.ec2 = boto3.client('ec2', region_name=self.region)
    
    def _save_action_to_memory(self, instance_id: str, action_type: str) -> None:
        """Save executed action to state_memory.json for cooldown tracking."""
        try:
            # Load existing memory
            memory = {"version": 1, "last_updated": datetime.utcnow().isoformat(), "actions": {}}
            if os.path.exists(MEMORY_FILE):
                with open(MEMORY_FILE, 'r') as f:
                    memory = json.load(f)
            
            # Update action for this instance
            memory['actions'][instance_id] = {
                'action': action_type,
                'timestamp': time.time(),
                'datetime': datetime.utcnow().isoformat()
            }
            memory['last_updated'] = datetime.utcnow().isoformat()
            
            # Save back to file
            with open(MEMORY_FILE, 'w') as f:
                json.dump(memory, f, indent=2)
            
            logger.info(f"   Memory saved: {instance_id} → {action_type}")
        
        except Exception as e:
            logger.warning(f"Could not save to memory: {e}")

    # =========================================================
    # MAIN EXECUTION
    # =========================================================
    def act(self, insights: List[Dict[str, Any]]) -> Dict[str, Any]:

        logger.info("=" * 60)
        logger.info("ACTOR AGENT - START (FINAL FIXED)")
        logger.info("=" * 60)

        execution_results = {
            'source': 'actor_agent',
            'timestamp': datetime.utcnow().isoformat(),  # ⭐ REQUIRED
            'safe_mode': SAFE_MODE,
            'actions_executed': [],
            'actions_skipped': [],
            'actions_failed': [],
            'total_actions': len(insights),
            'total_executed': 0,
            'execution_details': []
        }

        if not insights:
            logger.info("No insights to process")
            return execution_results

        for i, insight in enumerate(insights[:MAX_ACTIONS_PER_CYCLE]):

            action_type = insight.get('type')
            target = insight.get('target')
            risk = insight.get('risk_level', 'low')

            logger.info(f"\n[{i+1}] {action_type} → {target} (risk={risk})")

            if not self._should_execute_action(insight):
                logger.info("  ⊘ SKIPPED")
                execution_results['actions_skipped'].append(insight)
                continue

            try:
                result = self._execute_action(insight)

                if result.get('success'):
                    logger.info("  ✓ SUCCESS")
                    execution_results['actions_executed'].append(result)
                    execution_results['total_executed'] += 1
                else:
                    logger.error(f"  ✗ FAILED: {result.get('error')}")
                    execution_results['actions_failed'].append(result)

                execution_results['execution_details'].append(result)

            except Exception as e:
                logger.error(f"  ✗ EXCEPTION: {e}")
                execution_results['actions_failed'].append({
                    'type': action_type,
                    'target': target,
                    'success': False,
                    'error': str(e),
                    'timestamp': datetime.utcnow().isoformat()
                })

        logger.info("=" * 60)
        logger.info("ACTOR AGENT - END")
        logger.info("=" * 60)

        return execution_results

    # =========================================================
    # SAFETY
    # =========================================================
    def _should_execute_action(self, insight):

        action_type = insight.get('type')
        risk = insight.get('risk_level', 'low')

        if action_type in ['wait_for_metrics', 'keep_running', 'monitor_cpu']:
            return False

        if SAFE_MODE and risk not in ['low', 'info']:
            return False

        return True

    # =========================================================
    # ROUTER
    # =========================================================
    def _execute_action(self, insight):

        action = insight.get('type')
        target = insight.get('target')

        if action == 'start_instance':
            return self._start_instance(target)

        elif action == 'stop_instance':
            return self._stop_instance(target)

        elif action == 'downsize_instance':
            return self._downsize_instance(target)

        elif action == 'scale_up':
            return self._scale_up_instance(target)

        elif action == 'consolidate_instance':
            return self._consolidate_instance(target)

        elif action == 'terminate_instance':
            return self._terminate_instance(target)

        else:
            return {
                'type': action,
                'target': target,
                'success': False,
                'error': f'Unknown action: {action}',
                'timestamp': datetime.utcnow().isoformat()
            }

    # =========================================================
    # ACTIONS
    # =========================================================

    def _start_instance(self, instance_id):
        try:
            self.ec2.start_instances(InstanceIds=[instance_id])
            logger.info(f"  Instance {instance_id} started")
            
            #  Save action to memory for cooldown tracking
            self._save_action_to_memory(instance_id, 'start')

            return {
                'type': 'start_instance',
                'target': instance_id,
                'success': True,
                'timestamp': datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                'type': 'start_instance',
                'target': instance_id,
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }

    def _stop_instance(self, instance_id):
        try:
            self.ec2.stop_instances(InstanceIds=[instance_id])
            logger.info(f"  Instance {instance_id} stopped")
            
            #  Save action to memory for cooldown tracking
            self._save_action_to_memory(instance_id, 'stop')

            return {   #  FIXED BUG HERE
                'type': 'stop_instance',
                'target': instance_id,
                'success': True,
                'timestamp': datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                'type': 'stop_instance',
                'target': instance_id,
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }

    def _downsize_instance(self, instance_id):
        try:
            res = self.ec2.describe_instances(InstanceIds=[instance_id])
            current = res['Reservations'][0]['Instances'][0]['InstanceType']

            mapping = {
                't3.large': 't3.medium',
                't3.medium': 't3.small',
                't3.small': 't3.micro'
            }

            new_type = mapping.get(current)

            if not new_type:
                return {
                    'success': False,
                    'error': f'Cannot downsize {current}',
                    'timestamp': datetime.utcnow().isoformat()
                }

            self.ec2.stop_instances(InstanceIds=[instance_id])
            waiter = self.ec2.get_waiter('instance_stopped')
            waiter.wait(InstanceIds=[instance_id])

            self.ec2.modify_instance_attribute(
                InstanceId=instance_id,
                InstanceType={'Value': new_type}
            )

            self.ec2.start_instances(InstanceIds=[instance_id])
            
            #  Save action to memory
            self._save_action_to_memory(instance_id, 'downsize')

            return {
                'type': 'downsize_instance',
                'target': instance_id,
                'success': True,
                'old_type': current,
                'new_type': new_type,
                'timestamp': datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }

    def _scale_up_instance(self, instance_id):
        try:
            res = self.ec2.describe_instances(InstanceIds=[instance_id])
            current = res['Reservations'][0]['Instances'][0]['InstanceType']

            mapping = {
                't3.micro': 't3.small',
                't3.small': 't3.medium',
                't3.medium': 't3.large'
            }

            new_type = mapping.get(current)

            if not new_type:
                return {
                    'success': False,
                    'error': f'Cannot scale {current}',
                    'timestamp': datetime.utcnow().isoformat()
                }

            self.ec2.stop_instances(InstanceIds=[instance_id])
            waiter = self.ec2.get_waiter('instance_stopped')
            waiter.wait(InstanceIds=[instance_id])

            self.ec2.modify_instance_attribute(
                InstanceId=instance_id,
                InstanceType={'Value': new_type}
            )

            self.ec2.start_instances(InstanceIds=[instance_id])
            
            #  Save action to memory
            self._save_action_to_memory(instance_id, 'scale_up')

            return {
                'type': 'scale_up',
                'target': instance_id,
                'success': True,
                'old_type': current,
                'new_type': new_type,
                'timestamp': datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }

    def _consolidate_instance(self, instance_id):
        return self._downsize_instance(instance_id)

    def _terminate_instance(self, instance_id):

        if SAFE_MODE:
            return {
                'type': 'terminate_instance',
                'target': instance_id,
                'success': False,
                'error': 'Blocked in SAFE_MODE',
                'timestamp': datetime.utcnow().isoformat()
            }

        try:
            self.ec2.terminate_instances(InstanceIds=[instance_id])

            return {
                'type': 'terminate_instance',
                'target': instance_id,
                'success': True,
                'timestamp': datetime.utcnow().isoformat()
            }

        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'timestamp': datetime.utcnow().isoformat()
            }