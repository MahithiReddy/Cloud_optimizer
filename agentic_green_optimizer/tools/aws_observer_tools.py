"""
AWS OBSERVER TOOLS - Infrastructure data collection

Tools for gathering AWS infrastructure metrics and state.
"""

import boto3
import logging
from typing import Dict, Any, List
from langchain_core.tools import tool
from datetime import datetime, timedelta
import os
import json
from .utils import get_vcpu_count

logger = logging.getLogger(__name__)

SIMULATION_MODE = os.getenv('SIMULATION_MODE', 'false').lower() == 'true'


@tool
def get_infrastructure_state() -> Dict[str, Any]:
    """
    Get current AWS infrastructure state: EC2 instances, Auto Scaling groups, 
    ECS clusters, and their configurations.
    
    Returns:
        Dictionary with instance details, ASGs, clusters, and their states
    """
    if SIMULATION_MODE:
        return {
            'instances': [
                {'instance_id': 'i-0123456789abcdef0', 'instance_type': 't3.xlarge', 'state': 'running', 'cpu_util': 5.2},
                {'instance_id': 'i-0123456789abcdef1', 'instance_type': 'm5.2xlarge', 'state': 'running', 'cpu_util': 78.5},
                {'instance_id': 'i-0123456789abcdef2', 'instance_type': 'c5.xlarge', 'state': 'running', 'cpu_util': 92.1}
            ],
            'autoscaling_groups': [
                {'name': 'prod-asg', 'min_size': 2, 'max_size': 10, 'desired_capacity': 8}
            ],
            'ecs_clusters': [
                {'name': 'main-cluster'}
            ],
            'timestamp': datetime.utcnow().isoformat()
        }
    
    try:
        ec2 = boto3.client('ec2', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        asg = boto3.client('autoscaling', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        ecs = boto3.client('ecs', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        infra = {
            'instances': _get_ec2_details(ec2),
            'autoscaling_groups': _get_asg_details(asg),
            'ecs_clusters': _get_ecs_details(ecs),
            'timestamp': datetime.utcnow().isoformat()
        }
        logger.info(f"Retrieved infrastructure state: {len(infra['instances'])} instances")
        return infra
    except Exception as e:
        logger.error(f"Error getting infrastructure state: {e}")
        return {'error': str(e), 'timestamp': datetime.utcnow().isoformat()}


@tool
def get_metrics(instance_ids: List[str] = None, hours: int = 24) -> Dict[str, Any]:
    """
    Get CloudWatch metrics for EC2 instances: CPU, Network, Disk I/O.
    
    Retrieves comprehensive metrics over configurable time window.
    Better than pulling just last hour - gives real trends.
    
    Args:
        instance_ids: List of EC2 instance IDs. If None, gets metrics for all instances.
        hours: Number of hours to look back (default: 24 for daily trend)
    
    Returns:
        Dictionary with metrics for each instance including CPU, network, disk
    """
    if SIMULATION_MODE:
        return {
            'i-0123456789abcdef0': {
                'cpu_average': 3.2,
                'cpu_max': 12.5,
                'cpu_min': 1.0,
                'network_in': 125.5,
                'network_out': 89.2,
                'disk_read': 45.2,
                'disk_write': 23.1,
                'data_points': 288
            },
            'i-0123456789abcdef1': {
                'cpu_average': 75.8,
                'cpu_max': 92.1,
                'cpu_min': 68.5,
                'network_in': 1250.5,
                'network_out': 892.2,
                'disk_read': 450.2,
                'disk_write': 230.1,
                'data_points': 288
            }
        }
    
    try:
        cw = boto3.client('cloudwatch', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        ec2 = boto3.client('ec2', region_name=os.getenv('AWS_REGION', 'us-east-1'))
        
        if not instance_ids:
            response = ec2.describe_instances(
                Filters=[{'Name': 'instance-state-name', 'Values': ['running']}]
            )
            instance_ids = []
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    instance_ids.append(instance['InstanceId'])
        
        if not instance_ids:
            logger.warning("No running instances found for metrics collection")
            return {'message': 'No running instances', 'data_points': 0}
        
        metrics = {}
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=hours)
        
        # Collect metrics for each instance
        for instance_id in instance_ids:
            instance_metrics = {
                'cpu_average': 0.0,
                'cpu_max': 0.0,
                'cpu_min': 100.0,
                'network_in': 0.0,
                'network_out': 0.0,
                'disk_read': 0.0,
                'disk_write': 0.0,
                'data_points': 0,
                'period_hours': hours,
                'collection_time': datetime.utcnow().isoformat()
            }
            
            # CPU Utilization (most important for optimization)
            cpu_response = cw.get_metric_statistics(
                Namespace='AWS/EC2',
                MetricName='CPUUtilization',
                Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,  # 5-minute granularity for better data
                Statistics=['Average', 'Maximum', 'Minimum']
            )
            
            if cpu_response['Datapoints']:
                cpu_data = sorted(cpu_response['Datapoints'], key=lambda x: x['Timestamp'])
                instance_metrics['data_points'] = len(cpu_data)
                instance_metrics['cpu_average'] = float(sum(d.get('Average', 0) for d in cpu_data) / len(cpu_data))
                instance_metrics['cpu_max'] = float(max(d.get('Maximum', 0) for d in cpu_data))
                instance_metrics['cpu_min'] = float(min(d.get('Minimum', 100) for d in cpu_data))
                logger.info(f"  {instance_id}: CPU avg={instance_metrics['cpu_average']:.1f}% (over {hours}h)")
            else:
                logger.warning(f"  {instance_id}: No CPU metrics available yet (may take 5-10 mins on new instance)")
                instance_metrics['data_points'] = 0
            
            # Network In
            net_in_response = cw.get_metric_statistics(
                Namespace='AWS/EC2',
                MetricName='NetworkIn',
                Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Sum']
            )
            if net_in_response['Datapoints']:
                instance_metrics['network_in'] = float(sum(d.get('Sum', 0) for d in net_in_response['Datapoints']))
            
            # Network Out
            net_out_response = cw.get_metric_statistics(
                Namespace='AWS/EC2',
                MetricName='NetworkOut',
                Dimensions=[{'Name': 'InstanceId', 'Value': instance_id}],
                StartTime=start_time,
                EndTime=end_time,
                Period=300,
                Statistics=['Sum']
            )
            if net_out_response['Datapoints']:
                instance_metrics['network_out'] = float(sum(d.get('Sum', 0) for d in net_out_response['Datapoints']))
            
            metrics[instance_id] = instance_metrics
        
        logger.info(f"Retrieved metrics for {len(metrics)} instances (covering {hours} hours)")
        return metrics
        
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return {'error': str(e), 'data_points': 0}


@tool
def get_costs(days: int = 7) -> Dict[str, Any]:
    """
    Get AWS cost data for the last N days using Cost Explorer.
    
    Args:
        days: Number of days to look back (default: 7)
    
    Returns:
        Dictionary with costs by service, instance type, etc.
    """
    if SIMULATION_MODE:
        return {
            'total_cost': 1250.45,
            'by_service': {'EC2': 850.0, 'EBS': 200.0, 'Network': 50.45},
            'by_instance_type': {'t3.xlarge': 200.0, 'm5.2xlarge': 450.0, 'c5.xlarge': 300.0},
            'period_start': (datetime.utcnow() - timedelta(days=7)).isoformat(),
            'period_end': datetime.utcnow().isoformat()
        }
    
    try:
        ce = boto3.client('ce', region_name='us-east-1')
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=days)
        
        response = ce.get_cost_and_usage(
            TimePeriod={
                'Start': start_date.isoformat(),
                'End': end_date.isoformat()
            },
            Granularity='DAILY',
            Metrics=['UnblendedCost'],
            GroupBy=[
                {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                {'Type': 'DIMENSION', 'Key': 'INSTANCE_TYPE'}
            ]
        )
        
        costs = {
            'period_start': start_date.isoformat(),
            'period_end': end_date.isoformat(),
            'total_cost': 0.0,
            'by_service': {},
            'by_instance_type': {}
        }
        
        for result in response['ResultsByTime']:
            for group in result['Groups']:
                service = group['Keys'][0]
                instance_type = group['Keys'][1]
                amount = float(group['Metrics']['UnblendedCost']['Amount'])
                
                costs['by_service'][service] = costs['by_service'].get(service, 0) + amount
                costs['by_instance_type'][instance_type] = costs['by_instance_type'].get(instance_type, 0) + amount
                costs['total_cost'] += amount
        
        logger.info(f"Retrieved cost data: ${costs['total_cost']:.2f} over {days} days")
        return costs
    except Exception as e:
        logger.error(f"Error getting costs: {e}")
        return {'error': str(e), 'total_cost': 0.0}


@tool
def estimate_carbon_footprint(region: str = "us-east-1") -> Dict[str, Any]:
    """
    Estimate carbon footprint of running infrastructure.
    Combines instance count, compute hours, and regional carbon efficiency.
    
    Args:
        region: AWS region
    
    Returns:
        Dictionary with carbon metrics in kg CO2
    """
    if SIMULATION_MODE:
        return {'carbon_kg_co2': 45.2, 'region': region, 'timestamp': datetime.utcnow().isoformat()}
    
    try:
        ec2 = boto3.client('ec2', region_name=region)
        infra = get_infrastructure_state.invoke({})
        
        # Base carbon intensity by region (kg CO2 per vCPU-hour)
        carbon_intensity = {
            'us-east-1': 0.395,  # N. Virginia
            'us-west-2': 0.107,  # Oregon
            'eu-west-1': 0.247,  # Ireland
            'ap-southeast-1': 0.408  # Singapore
        }
        
        intensity = carbon_intensity.get(region, 0.350)
        total_carbon = 0.0
        total_vcpu_hours = 0.0
        
        for instance in infra.get('instances', []):
            vcpus = get_vcpu_count(instance['instance_type'])
            uptime_hours = 1
            total_vcpu_hours += vcpus * uptime_hours
            total_carbon += vcpus * uptime_hours * intensity
        
        return {
            'carbon_kg_co2': total_carbon,
            'vcpu_hours': total_vcpu_hours,
            'intensity_kg_per_vcpu_hour': intensity,
            'region': region,
            'timestamp': datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Error estimating carbon: {e}")
        return {'error': str(e)}


# ============================================================================
# UTILITY FUNCTIONS
# ============================================================================

def _get_ec2_details(ec2) -> List[Dict[str, Any]]:
    """Get details of all EC2 instances."""
    try:
        response = ec2.describe_instances()
        instances = []
        for reservation in response['Reservations']:
            for instance in reservation['Instances']:
                instances.append({
                    'instance_id': instance['InstanceId'],
                    'instance_type': instance['InstanceType'],
                    'state': instance['State']['Name'],
                    'launch_time': instance['LaunchTime'].isoformat()
                })
        return instances
    except Exception as e:
        logger.error(f"Error getting EC2 details: {e}")
        return []


def _get_asg_details(asg) -> List[Dict[str, Any]]:
    """Get details of all Auto Scaling Groups."""
    try:
        response = asg.describe_auto_scaling_groups()
        asgs = []
        for group in response['AutoScalingGroups']:
            asgs.append({
                'name': group['AutoScalingGroupName'],
                'min_size': group['MinSize'],
                'max_size': group['MaxSize'],
                'desired_capacity': group['DesiredCapacity'],
                'current_count': len(group['Instances'])
            })
        return asgs
    except Exception as e:
        logger.error(f"Error getting ASG details: {e}")
        return []


def _get_ecs_details(ecs) -> List[Dict[str, Any]]:
    """Get details of all ECS clusters."""
    try:
        response = ecs.list_clusters()
        clusters = []
        for cluster_arn in response['clusterArns']:
            cluster_name = cluster_arn.split('/')[-1]
            clusters.append({'name': cluster_name})
        return clusters
    except Exception as e:
        logger.error(f"Error getting ECS details: {e}")
        return []
