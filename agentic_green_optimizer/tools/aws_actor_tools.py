"""
AWS ACTOR TOOLS - Infrastructure modification

Tools for executing optimization actions on AWS infrastructure.
"""

import boto3
import logging
from typing import Dict, Any, List
from langchain_core.tools import tool
from datetime import datetime
import os

logger = logging.getLogger(__name__)

SIMULATION_MODE = os.getenv('SIMULATION_MODE', 'false').lower() == 'true'


@tool
def resize_instance(instance_id: str, new_instance_type: str) -> Dict[str, Any]:
    """
    Resize an EC2 instance to a different instance type (must stop instance first).
    
    Args:
        instance_id: EC2 instance ID to resize
        new_instance_type: Target instance type (e.g., 't3.medium')
    
    Returns:
        Dictionary with resize status and details
    """
    if SIMULATION_MODE:
        return {'success': True, 'instance_id': instance_id, 'new_type': new_instance_type, 'action': 'resize'}
    
    try:
        ec2 = boto3.client('ec2', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        response = ec2.describe_instances(InstanceIds=[instance_id])
        instance = response['Reservations'][0]['Instances'][0]
        old_type = instance['InstanceType']
        
        ec2.stop_instances(InstanceIds=[instance_id])
        logger.info(f"Stopped instance {instance_id} for resizing")
        
        waiter = ec2.get_waiter('instance_stopped')
        waiter.wait(InstanceIds=[instance_id])
        
        ec2.modify_instance_attribute(InstanceId=instance_id, InstanceType={'Value': new_instance_type})
        logger.info(f"Modified instance type from {old_type} to {new_instance_type}")
        
        ec2.start_instances(InstanceIds=[instance_id])
        logger.info(f"Started instance {instance_id}")
        
        return {
            'success': True,
            'instance_id': instance_id,
            'old_type': old_type,
            'new_type': new_instance_type,
            'action': 'resize',
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error resizing instance: {e}")
        return {'success': False, 'error': str(e), 'instance_id': instance_id}


@tool
def adjust_autoscaling_group(asg_name: str, min_size: int = None, 
                             max_size: int = None, desired_capacity: int = None) -> Dict[str, Any]:
    """
    Adjust Auto Scaling Group parameters: min/max/desired capacity.
    
    Args:
        asg_name: Name of the Auto Scaling Group
        min_size: Minimum number of instances
        max_size: Maximum number of instances
        desired_capacity: Desired number of instances
    
    Returns:
        Dictionary with adjustment status
    """
    if SIMULATION_MODE:
        return {'success': True, 'asg_name': asg_name, 'min_size': min_size, 'max_size': max_size}
    
    try:
        asg = boto3.client('autoscaling', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        update_params = {'AutoScalingGroupName': asg_name}
        if min_size is not None:
            update_params['MinSize'] = min_size
        if max_size is not None:
            update_params['MaxSize'] = max_size
        if desired_capacity is not None:
            update_params['DesiredCapacity'] = desired_capacity
        
        asg.update_auto_scaling_group(**update_params)
        logger.info(f"Updated ASG {asg_name}: min={min_size}, max={max_size}, desired={desired_capacity}")
        
        return {
            'success': True,
            'asg_name': asg_name,
            'min_size': min_size,
            'max_size': max_size,
            'desired_capacity': desired_capacity,
            'action': 'asg_update',
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error updating ASG: {e}")
        return {'success': False, 'error': str(e), 'asg_name': asg_name}


@tool
def terminate_idle_instance(instance_id: str) -> Dict[str, Any]:
    """
    Terminate an underutilized EC2 instance.
    
    Args:
        instance_id: EC2 instance ID to terminate
    
    Returns:
        Dictionary with termination status
    """
    if SIMULATION_MODE:
        return {'success': True, 'instance_id': instance_id, 'action': 'terminate'}
    
    try:
        ec2 = boto3.client('ec2', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        ec2.terminate_instances(InstanceIds=[instance_id])
        logger.info(f"Terminated idle instance {instance_id}")
        
        return {
            'success': True,
            'instance_id': instance_id,
            'action': 'terminate',
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error terminating instance: {e}")
        return {'success': False, 'error': str(e), 'instance_id': instance_id}


@tool
def purchase_reserved_instances(instance_type: str, count: int, term: str = "ONE_YEAR") -> Dict[str, Any]:
    """
    Purchase Reserved Instances for long-term cost savings.
    
    Args:
        instance_type: EC2 instance type (e.g., 't3.medium')
        count: Number of instances to reserve
        term: Term length ('ONE_YEAR' or 'THREE_YEARS')
    
    Returns:
        Dictionary with purchase confirmation
    """
    if SIMULATION_MODE:
        return {'success': True, 'instance_type': instance_type, 'count': count, 'action': 'purchase_ri'}
    
    try:
        ec2 = boto3.client('ec2', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        response = ec2.purchase_reserved_instances_offering(
            InstanceCount=count,
            ReservedInstancesOfferingId=instance_type,
            InstanceType=instance_type,
            AvailabilityZone=os.getenv('AWS_REGION', 'us-east-1') + 'a',
            Term=term
        )
        
        logger.info(f"Purchased {count} reserved instances of type {instance_type}")
        return {
            'success': True,
            'instance_type': instance_type,
            'count': count,
            'term': term,
            'action': 'purchase_ri',
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error purchasing reserved instances: {e}")
        return {'success': False, 'error': str(e)}
