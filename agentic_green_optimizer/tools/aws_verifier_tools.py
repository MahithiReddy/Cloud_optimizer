"""
AWS VERIFIER TOOLS - Validation and health checking

Tools for verifying optimization results and checking infrastructure health.
"""

import boto3
import logging
from typing import Dict, Any
from langchain_core.tools import tool
from datetime import datetime, timedelta
import os

logger = logging.getLogger(__name__)

SIMULATION_MODE = os.getenv('SIMULATION_MODE', 'false').lower() == 'true'


@tool
def verify_instance_health(instance_id: str) -> Dict[str, Any]:
    """
    Check if an instance is healthy after modifications.
    
    Args:
        instance_id: EC2 instance ID to check
    
    Returns:
        Dictionary with health status
    """
    if SIMULATION_MODE:
        return {'instance_id': instance_id, 'health': 'healthy', 'status_checks': 'passed'}
    
    try:
        ec2 = boto3.client('ec2', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        response = ec2.describe_instance_status(InstanceIds=[instance_id])
        if not response['InstanceStatuses']:
            return {'instance_id': instance_id, 'error': 'Instance not found'}
        
        status = response['InstanceStatuses'][0]
        
        return {
            'instance_id': instance_id,
            'instance_state': status['InstanceStatus']['Status'],
            'system_state': status['SystemStatus']['Status'],
            'health': 'healthy' if status['InstanceStatus']['Status'] == 'ok' else 'degraded',
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error checking instance health: {e}")
        return {'error': str(e), 'instance_id': instance_id}


@tool
def compare_metrics(instance_id: str, metric_type: str = "CPUUtilization") -> Dict[str, Any]:
    """
    Compare current metrics with historical average to detect degradation.
    
    Args:
        instance_id: EC2 instance ID
        metric_type: Metric name (CPUUtilization, NetworkIn, etc.)
    
    Returns:
        Dictionary with comparison results
    """
    if SIMULATION_MODE:
        return {'instance_id': instance_id, 'change_percent': 2.5, 'status': 'improved'}
    
    try:
        cw = boto3.client('cloudwatch', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=2)
        
        response = cw.get_metric_statistics(
            Namespace='AWS/EC2',
            MetricName=metric_type,
            Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
            StartTime=start_time,
            EndTime=end_time,
            Period=300,
            Statistics=['Average']
        )
        
        if len(response['Datapoints']) < 2:
            return {'instance_id': instance_id, 'insufficient_data': True}
        
        datapoints = sorted(response['Datapoints'], key=lambda x: x['Timestamp'])
        mid = len(datapoints) // 2
        
        before_avg = sum(d['Average'] for d in datapoints[:mid]) / len(datapoints[:mid])
        after_avg = sum(d['Average'] for d in datapoints[mid:]) / len(datapoints[mid:])
        
        change_percent = ((after_avg - before_avg) / before_avg * 100) if before_avg > 0 else 0
        
        return {
            'instance_id': instance_id,
            'metric': metric_type,
            'before_average': before_avg,
            'after_average': after_avg,
            'change_percent': change_percent,
            'status': 'improved' if change_percent < 0 else 'degraded',
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error comparing metrics: {e}")
        return {'error': str(e)}
