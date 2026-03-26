"""
Observer Module

Responsible for gathering data from AWS infrastructure:
- CloudWatch metrics
- Cost data
- Infrastructure state (EC2, ASG, ECS)
- Carbon footprint data
"""

import boto3
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List
import random

logger = logging.getLogger(__name__)

class Observer:
    """Observes AWS infrastructure state."""
    
    def __init__(self, simulation=False):
        """Initialize AWS clients."""
        self.simulation = simulation
        if not simulation:
            self.cloudwatch = boto3.client('cloudwatch')
            self.ec2 = boto3.client('ec2')
            self.cost_explorer = boto3.client('ce')
            self.autoscaling = boto3.client('autoscaling')
            self.ecs = boto3.client('ecs')
            self.logs = boto3.client('logs')  # For audit logs
        else:
            logger.info("Running in simulation mode - no AWS clients initialized")
    
    def observe(self) -> Dict[str, Any]:
        """Gather observations from AWS."""
        logger.info("Gathering observations")
        
        if self.simulation:
            return self._simulate_observations()
        
        observations = {
            'metrics': self._get_metrics(),
            'costs': self._get_costs(),
            'infrastructure': self._get_infrastructure_state(),
            'carbon': self._get_carbon_footprint(),
            'timestamp': datetime.utcnow().isoformat()
        }
        
        return observations
    
    def _get_metrics(self) -> Dict[str, Any]:
        """Get CloudWatch metrics for the last hour."""
        try:
            end_time = datetime.utcnow()
            start_time = end_time - timedelta(hours=1)
            
            # Get CPU utilization for EC2 instances
            response = self.cloudwatch.get_metric_data(
                MetricDataQueries=[
                    {
                        'Id': 'cpu_util',
                        'MetricStat': {
                            'Metric': {
                                'Namespace': 'AWS/EC2',
                                'MetricName': 'CPUUtilization'
                            },
                            'Period': 300,
                            'Stat': 'Average'
                        }
                    }
                ],
                StartTime=start_time,
                EndTime=end_time
            )
            
            metrics = {}
            for result in response['MetricDataResults']:
                if result['Values']:
                    metrics[result['Id']] = {
                        'average': sum(result['Values']) / len(result['Values']),
                        'timestamps': result['Timestamps']
                    }
            
            return metrics
        except Exception as e:
            logger.error(f"Error getting metrics: {e}")
            return {}
    
    def _get_costs(self) -> Dict[str, Any]:
        """Get cost data for the last 24 hours."""
        try:
            end_date = datetime.utcnow().date()
            start_date = end_date - timedelta(days=1)
            
            response = self.cost_explorer.get_cost_and_usage(
                TimePeriod={
                    'Start': start_date.isoformat(),
                    'End': end_date.isoformat()
                },
                Granularity='DAILY',
                Metrics=['BlendedCost'],
                GroupBy=[
                    {'Type': 'DIMENSION', 'Key': 'SERVICE'},
                    {'Type': 'DIMENSION', 'Key': 'AZ'}
                ]
            )
            
            costs = {}
            for group in response['ResultsByTime'][0]['Groups']:
                service = group['Keys'][0]
                az = group['Keys'][1]
                amount = float(group['Metrics']['BlendedCost']['Amount'])
                costs[f"{service}_{az}"] = amount
            
            return costs
        except Exception as e:
            logger.error(f"Error getting costs: {e}")
            return {}
    
    def _get_infrastructure_state(self) -> Dict[str, Any]:
        """Get current infrastructure state."""
        try:
            # EC2 instances
            ec2_response = self.ec2.describe_instances()
            instances = []
            for reservation in ec2_response['Reservations']:
                for instance in reservation['Instances']:
                    instances.append({
                        'id': instance['InstanceId'],
                        'type': instance['InstanceType'],
                        'state': instance['State']['Name'],
                        'az': instance['Placement']['AvailabilityZone']
                    })
            
            # Auto Scaling Groups
            asg_response = self.autoscaling.describe_auto_scaling_groups()
            asgs = []
            for asg in asg_response['AutoScalingGroups']:
                asgs.append({
                    'name': asg['AutoScalingGroupName'],
                    'min_size': asg['MinSize'],
                    'max_size': asg['MaxSize'],
                    'desired_capacity': asg['DesiredCapacity'],
                    'instances': [i['InstanceId'] for i in asg['Instances']]
                })
            
            # ECS clusters and services
            ecs_clusters = self.ecs.list_clusters()['clusterArns']
            ecs_services = []
            for cluster in ecs_clusters:
                services = self.ecs.list_services(cluster=cluster)['serviceArns']
                for service in services:
                    service_desc = self.ecs.describe_services(
                        cluster=cluster,
                        services=[service]
                    )['services'][0]
                    ecs_services.append({
                        'cluster': cluster,
                        'service': service,
                        'desired_count': service_desc['desiredCount'],
                        'running_count': service_desc['runningCount']
                    })
            
            return {
                'ec2_instances': instances,
                'auto_scaling_groups': asgs,
                'ecs_services': ecs_services
            }
        except Exception as e:
            logger.error(f"Error getting infrastructure state: {e}")
            return {}
    
    def _get_carbon_footprint(self) -> Dict[str, Any]:
        """Get carbon footprint data (simplified - in real AWS, use Cost Explorer with emissions data)."""
        # Note: AWS Carbon Footprint Tool data is available via Cost Explorer API
        # For simplicity, we'll estimate based on region and usage
        try:
            # This is a placeholder - real implementation would query Cost Explorer
            # with service usage and region-based emission factors
            return {
                'estimated_co2_kg': 100.0,  # Placeholder
                'region_emissions_factor': 0.5  # kg CO2 per kWh
            }
        except Exception as e:
            logger.error(f"Error getting carbon footprint: {e}")
            return {}
    
    def _simulate_observations(self) -> Dict[str, Any]:
        """Generate synthetic observations for simulation mode."""
        logger.info("Generating simulated observations")
        
        import random
        
        # Generate more comprehensive synthetic data
        cpu_util = random.uniform(10, 90)
        gpu_util = random.uniform(0, 95) if random.random() > 0.3 else 0  # 70% chance of GPU
        
        # Simulate time-series data (last 12 readings)
        timestamps = [datetime.utcnow() - timedelta(minutes=i*5) for i in range(12)]
        
        metrics = {
            'cpu_util': {
                'average': cpu_util,
                'timestamps': timestamps,
                'values': [cpu_util + random.uniform(-10, 10) for _ in range(12)]
            },
            'gpu_util': {
                'average': gpu_util,
                'timestamps': timestamps,
                'values': [gpu_util + random.uniform(-15, 15) for _ in range(12)] if gpu_util > 0 else []
            },
            'memory_util': {
                'average': random.uniform(40, 85),
                'timestamps': timestamps,
                'values': [random.uniform(40, 85) for _ in range(12)]
            },
            'network_io': {
                'average': random.uniform(50, 200),
                'timestamps': timestamps,
                'values': [random.uniform(50, 200) for _ in range(12)]
            }
        }
        
        # Simulate costs with reasonable variation - ensure non-zero costs
        base_costs = {
            'EC2_us-east-1a': random.uniform(50, 200),
            'EC2_us-east-1b': random.uniform(30, 150),
            'RDS_us-east-1a': random.uniform(20, 100),
            'Lambda_us-east-1': random.uniform(5, 50),
            'S3_us-east-1': random.uniform(1, 20)
        }
        # Apply variation factor but always keep costs positive
        costs = {k: max(v * (0.8 + random.random() * 0.4), 1.0) for k, v in base_costs.items()}
        # Ensure at least one significant cost category
        if not costs or sum(costs.values()) < 50:
            costs['EC2_us-east-1a'] = random.uniform(80, 150)
        
        # Simulate infrastructure with more variety
        instances = []
        instance_types = ['t3.micro', 't3.small', 't3.medium', 't3.large', 'm5.large', 'c5.xlarge']
        azs = ['us-east-1a', 'us-east-1b', 'us-east-1c']
        
        for i in range(random.randint(3, 8)):
            instances.append({
                'id': f'i-sim-{i:03d}',
                'type': random.choice(instance_types),
                'state': random.choice(['running', 'running', 'running', 'stopped']),  # Mostly running
                'az': random.choice(azs),
                'cpu_util': cpu_util + random.uniform(-20, 20)
            })
        
        asgs = []
        for i in range(random.randint(1, 3)):
            asgs.append({
                'name': f'web-asg-{i}',
                'min_size': random.randint(1, 3),
                'max_size': random.randint(5, 15),
                'desired_capacity': random.randint(2, 8),
                'instances': [f'i-sim-{j:03d}' for j in range(random.randint(2, 6))]
            })
        
        ecs_services = []
        for i in range(random.randint(0, 2)):
            ecs_services.append({
                'cluster': f'app-cluster-{i}',
                'service': f'web-service-{i}',
                'desired_count': random.randint(2, 6),
                'running_count': random.randint(1, 6)
            })
        
        # Enhanced carbon footprint simulation
        region_factors = {
            'us-east-1': 0.5,  # Virginia - coal heavy
            'us-west-2': 0.3,  # Oregon - hydro heavy
            'eu-west-1': 0.2,  # Ireland - very green
        }
        region = random.choice(list(region_factors.keys()))
        base_emissions = sum(costs.values()) * 0.1 * region_factors[region]  # Rough estimate
        
        return {
            'metrics': metrics,
            'costs': costs,
            'infrastructure': {
                'ec2_instances': instances,
                'auto_scaling_groups': asgs,
                'ecs_services': ecs_services
            },
            'carbon': {
                'estimated_co2_kg': base_emissions,
                'region': region,
                'energy_consumption_kwh': sum(costs.values()) * 0.5  # Rough kWh estimate
            },
            'timestamp': datetime.utcnow().isoformat()
        }