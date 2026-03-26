"""
Verifier Module

Checks if actions degraded performance and rolls back if needed.
"""

import logging
import asyncio
from typing import Dict, Any, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class Verifier:
    """Verifies the results of actions."""

    def __init__(self, simulation=False):
        """Initialize the verifier."""
        self.simulation = simulation
        if not simulation:
            import boto3
            self.cloudwatch = boto3.client('cloudwatch')
            self.ec2 = boto3.client('ec2')
        else:
            logger.info("Running in simulation mode - verification will use synthetic checks")

    async def verify(self, actions_taken: List[Dict[str, Any]], pre_observations: Dict[str, Any]) -> Dict[str, Any]:
        """Verify action results asynchronously."""
        logger.info("Verifying action results")

        verification_results = {
            'actions_verified': [],
            'performance_impact': 'neutral',
            'rollback_needed': False,
            'rollback_actions': []
        }

        if not actions_taken:
            return verification_results

        # Wait for actions to take effect (async)
        # In simulation mode, use minimal delay; in production use 300
        await asyncio.sleep(0.1 if self.simulation else 300)

        for action_result in actions_taken:
            verification = self._verify_single_action(action_result, pre_observations)
            verification_results['actions_verified'].append(verification)

            if verification.get('status') == 'degraded':
                verification_results['performance_impact'] = 'negative'
                verification_results['rollback_needed'] = True
                rollback = self._create_rollback_action(action_result)
                if rollback:
                    verification_results['rollback_actions'].append(rollback)

        # Execute rollbacks if needed
        if verification_results['rollback_needed']:
            logger.warning("Performance degradation detected - executing rollbacks")
            self._execute_rollbacks(verification_results['rollback_actions'])

        return verification_results
    
    def _verify_single_action(self, action_result: Dict[str, Any], pre_obs: Dict[str, Any]) -> Dict[str, Any]:
        """Verify a single action's impact."""
        action = action_result.get('action', {})
        action_type = action.get('type')
        
        if self.simulation:
            # Simulate verification
            import random
            status = random.choice(['improved', 'neutral', 'degraded'])
            return {
                'action': action,
                'status': status,
                'metrics_before': pre_obs.get('metrics', {}),
                'metrics_after': self._simulate_post_metrics(pre_obs.get('metrics', {})),
                'verified_at': datetime.utcnow().isoformat()
            }
        
        try:
            if action_type == 'resize_instance':
                return self._verify_resize(action, pre_obs)
            elif action_type == 'modify_asg':
                return self._verify_asg_modification(action, pre_obs)
            elif action_type == 'scale_asg':
                return self._verify_scaling(action, pre_obs)
            else:
                return {
                    'action': action,
                    'status': 'unknown',
                    'verified_at': datetime.utcnow().isoformat()
                }
        except Exception as e:
            logger.error(f"Verification failed for {action}: {e}")
            return {
                'action': action,
                'status': 'error',
                'error': str(e),
                'verified_at': datetime.utcnow().isoformat()
            }
    
    def _verify_resize(self, action: Dict[str, Any], pre_obs: Dict[str, Any]) -> Dict[str, Any]:
        """Verify instance resize impact."""
        instance_id = action.get('target')
        
        # Get post-resize metrics
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=10)
        
        response = self.cloudwatch.get_metric_data(
            MetricDataQueries=[
                {
                    'Id': 'cpu_util',
                    'MetricStat': {
                        'Metric': {
                            'Namespace': 'AWS/EC2',
                            'MetricName': 'CPUUtilization',
                            'Dimensions': [
                                {'Name': 'InstanceId', 'Value': instance_id}
                            ]
                        },
                        'Period': 300,
                        'Stat': 'Average'
                    }
                }
            ],
            StartTime=start_time,
            EndTime=end_time
        )
        
        post_metrics = {}
        if response['MetricDataResults']:
            values = response['MetricDataResults'][0]['Values']
            if values:
                post_metrics['cpu_util'] = sum(values) / len(values)
        
        pre_cpu = pre_obs.get('metrics', {}).get('cpu_util', {}).get('average', 50)
        post_cpu = post_metrics.get('cpu_util', pre_cpu)
        
        # Check if performance is maintained (CPU not too high)
        if post_cpu > 90:
            status = 'degraded'
        elif post_cpu > pre_cpu * 1.5:  # Significant increase
            status = 'degraded'
        else:
            status = 'improved' if post_cpu < pre_cpu else 'neutral'
        
        return {
            'action': action,
            'status': status,
            'metrics_before': {'cpu_util': pre_cpu},
            'metrics_after': post_metrics,
            'verified_at': datetime.utcnow().isoformat()
        }
    
    def _verify_asg_modification(self, action: Dict[str, Any], pre_obs: Dict[str, Any]) -> Dict[str, Any]:
        """Verify ASG modification impact."""
        # Simplified verification - check if instances are running
        asg_name = action.get('target')
        
        response = self.ec2.describe_instances(
            Filters=[
                {'Name': 'tag:aws:autoscaling:groupName', 'Values': [asg_name]},
                {'Name': 'instance-state-name', 'Values': ['running']}
            ]
        )
        
        running_count = len(response['Reservations'])
        
        # Basic check - if we have running instances, assume OK
        status = 'improved' if running_count > 0 else 'degraded'
        
        return {
            'action': action,
            'status': status,
            'running_instances': running_count,
            'verified_at': datetime.utcnow().isoformat()
        }
    
    def _verify_scaling(self, action: Dict[str, Any], pre_obs: Dict[str, Any]) -> Dict[str, Any]:
        """Verify scaling impact."""
        # Check if desired capacity was achieved
        asg_name = action.get('target')
        expected_desired = action.get('new_desired')
        
        import boto3
        autoscaling = boto3.client('autoscaling')
        response = autoscaling.describe_auto_scaling_groups(
            AutoScalingGroupNames=[asg_name]
        )
        
        actual_desired = response['AutoScalingGroups'][0]['DesiredCapacity']
        
        status = 'improved' if actual_desired == expected_desired else 'degraded'
        
        return {
            'action': action,
            'status': status,
            'expected_desired': expected_desired,
            'actual_desired': actual_desired,
            'verified_at': datetime.utcnow().isoformat()
        }
    
    def _simulate_post_metrics(self, pre_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Simulate post-action metrics."""
        import random
        post = {}
        for key, value in pre_metrics.items():
            if isinstance(value, dict) and 'average' in value:
                # Slightly vary the average
                variation = random.uniform(-0.1, 0.1)
                post[key] = {'average': value['average'] * (1 + variation)}
        return post
    
    def _create_rollback_action(self, action_result: Dict[str, Any]) -> Dict[str, Any]:
        """Create rollback action for failed optimization."""
        action = action_result.get('action', {})
        action_type = action.get('type')
        
        if action_type == 'resize_instance':
            return {
                'type': 'resize_instance',
                'target': action['target'],
                'new_type': action.get('old_type', 't3.medium'),  # Would need to store this
                'reason': 'Rollback due to performance degradation'
            }
        # Add other rollback types as needed
        
        return None
    
    def _execute_rollbacks(self, rollback_actions: List[Dict[str, Any]]):
        """Execute rollback actions."""
        # This would call the Actor to execute rollbacks
        # For now, just log
        for rollback in rollback_actions:
            logger.info(f"Would rollback: {rollback}")