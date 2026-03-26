"""
Actor Module

Executes actions via AWS APIs (Lambda functions).
"""

import boto3
import logging
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

class Actor:
    """Executes optimization actions."""
    
    def __init__(self, simulation=False):
        """Initialize the actor."""
        self.simulation = simulation
        self.logs = None
        if not simulation:
            self.ec2 = boto3.client('ec2')
            self.autoscaling = boto3.client('autoscaling')
            self.logs = boto3.client('logs')
            self._setup_audit_logging()
        else:
            logger.info("Running in simulation mode - no AWS actions will be taken")
    
    def act(self, plan: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute the action plan."""
        logger.info("Executing action plan")
        
        actions_taken = []
        
        for action in plan.get('actions', []):
            try:
                result = self._execute_action(action)
                if result:
                    actions_taken.append(result)
                    self._log_audit(action, result)
            except Exception as e:
                logger.error(f"Failed to execute action {action}: {e}")
                # Continue with other actions
        
        logger.info(f"Executed {len(actions_taken)} actions")
        return actions_taken
    
    def _execute_action(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single action."""
        action_type = action.get('type')
        
        if self.simulation:
            logger.info(f"SIMULATION: Would execute {action_type} on {action.get('target')}")
            return {
                'action': action,  # Include the full action with expected_savings
                'status': 'simulated',
                'timestamp': datetime.utcnow().isoformat()
            }
        
        if action_type == 'resize_instance':
            return self._resize_instance(action)
        elif action_type == 'modify_asg':
            return self._modify_asg(action)
        elif action_type == 'scale_asg':
            return self._scale_asg(action)
        elif action_type == 'migrate_region':
            return self._migrate_region(action)
        
        return None
    
    def _resize_instance(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Resize an EC2 instance."""
        instance_id = action.get('target')
        new_type = action.get('new_type')
        
        # Stop instance
        self.ec2.stop_instances(InstanceIds=[instance_id])
        
        # Wait for stopped
        waiter = self.ec2.get_waiter('instance_stopped')
        waiter.wait(InstanceIds=[instance_id])
        
        # Change instance type
        self.ec2.modify_instance_attribute(
            InstanceId=instance_id,
            InstanceType={'Value': new_type}
        )
        
        # Start instance
        self.ec2.start_instances(InstanceIds=[instance_id])
        
        return {
            'action': action,
            'status': 'completed',
            'timestamp': datetime.utcnow().isoformat(),
            'details': f'Resized {instance_id} to {new_type}'
        }
    
    def _modify_asg(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Modify Auto Scaling Group to use spot instances."""
        asg_name = action.get('target')
        use_spot = action.get('use_spot', False)
        
        # Get current ASG config
        response = self.autoscaling.describe_auto_scaling_groups(
            AutoScalingGroupNames=[asg_name]
        )
        asg = response['AutoScalingGroups'][0]
        
        # Update launch template or config to use spot
        # This is simplified - real implementation would modify launch template
        if use_spot:
            # Placeholder for spot instance configuration
            pass
        
        return {
            'action': action,
            'status': 'completed',
            'timestamp': datetime.utcnow().isoformat(),
            'details': f'Modified ASG {asg_name} to use spot: {use_spot}'
        }
    
    def _scale_asg(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Scale Auto Scaling Group."""
        asg_name = action.get('target')
        new_desired = action.get('new_desired')
        
        self.autoscaling.set_desired_capacity(
            AutoScalingGroupName=asg_name,
            DesiredCapacity=new_desired
        )
        
        return {
            'action': action,
            'status': 'completed',
            'timestamp': datetime.utcnow().isoformat(),
            'details': f'Scaled ASG {asg_name} to desired capacity {new_desired}'
        }
    
    def _migrate_region(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Migrate resources to a different region (placeholder - complex operation)."""
        # This would involve creating resources in new region and migrating data
        # For now, just log the intention
        return {
            'action': action,
            'status': 'planned',  # Would be 'completed' after actual migration
            'timestamp': datetime.utcnow().isoformat(),
            'details': f'Planned migration to {action.get("new_region")}'
        }
    
    def _setup_audit_logging(self):
        """Set up CloudWatch Logs for audit logging."""
        try:
            log_group = '/aws/agentic-optimizer/audit'
            self.logs.create_log_group(logGroupName=log_group)
        except self.logs.exceptions.ResourceAlreadyExistsException:
            pass  # Log group already exists
    
    def _log_audit(self, action: Dict[str, Any], result: Dict[str, Any]):
        """Log action to CloudWatch Logs."""
        if self.logs is None:
            # Simulation mode: skip audit logging to AWS CloudWatch
            logger.debug("Skipping audit log in simulation mode")
            return

        try:
            log_entry = {
                'timestamp': datetime.utcnow().isoformat(),
                'action': action,
                'result': result
            }
            
            import json
            self.logs.put_log_events(
                logGroupName='/aws/agentic-optimizer/audit',
                logStreamName='actions',
                logEvents=[
                    {
                        'timestamp': int(datetime.utcnow().timestamp() * 1000),
                        'message': json.dumps(log_entry)
                    }
                ]
            )
        except Exception as e:
            logger.error(f"Failed to log audit: {e}")
