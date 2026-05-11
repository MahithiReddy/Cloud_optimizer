"""
UTILITIES - Common functions and constants

Shared utilities used across all tools.
"""

import logging

logger = logging.getLogger(__name__)


def get_vcpu_count(instance_type: str) -> int:
    """Get vCPU count for instance type."""
    vcpu_map = {
        't2.micro': 1, 't2.small': 1, 't2.medium': 2, 't2.large': 2, 't2.xlarge': 4,
        't3.micro': 2, 't3.small': 2, 't3.medium': 2, 't3.large': 2, 't3.xlarge': 4,
        'm5.large': 2, 'm5.xlarge': 4, 'm5.2xlarge': 8,
        'c5.large': 2, 'c5.xlarge': 4, 'c5.2xlarge': 8
    }
    return vcpu_map.get(instance_type, 2)


# Carbon intensity by region (kg CO2 per vCPU-hour)
CARBON_INTENSITY_BY_REGION = {
    'us-east-1': 0.395,    # N. Virginia
    'us-west-2': 0.107,    # Oregon
    'eu-west-1': 0.247,    # Ireland
    'ap-southeast-1': 0.408  # Singapore
}

# Instance type to vCPU mapping (expanded)
INSTANCE_TYPE_VCPU_MAP = {
    # T2 instances
    't2.nano': 1,
    't2.micro': 1,
    't2.small': 1,
    't2.medium': 2,
    't2.large': 2,
    't2.xlarge': 4,
    't2.2xlarge': 8,
    
    # T3 instances
    't3.nano': 2,
    't3.micro': 2,
    't3.small': 2,
    't3.medium': 2,
    't3.large': 2,
    't3.xlarge': 4,
    't3.2xlarge': 8,
    
    # M5 instances
    'm5.large': 2,
    'm5.xlarge': 4,
    'm5.2xlarge': 8,
    'm5.4xlarge': 16,
    
    # C5 instances
    'c5.large': 2,
    'c5.xlarge': 4,
    'c5.2xlarge': 8,
    'c5.4xlarge': 16,
    'c5.9xlarge': 36,
    
    # Default
    'default': 2
}


def get_instance_cost_per_hour(instance_type: str, region: str = 'us-east-1') -> float:
    """
    Estimated on-demand cost per hour for instance type.
    Returns approximate US pricing (actual prices vary by region and update frequently).
    """
    costs = {
        't3.micro': 0.0104,
        't3.small': 0.0208,
        't3.medium': 0.0416,
        't3.large': 0.0832,
        't3.xlarge': 0.1664,
        't3.2xlarge': 0.3328,
        
        'm5.large': 0.096,
        'm5.xlarge': 0.192,
        'm5.2xlarge': 0.384,
        
        'c5.large': 0.085,
        'c5.xlarge': 0.17,
        'c5.2xlarge': 0.34,
    }
    return costs.get(instance_type, 0.1)  # Default estimate


def calculate_monthly_cost(instance_type: str, hours_per_month: int = 730) -> float:
    """Calculate estimated monthly cost for instance type."""
    hourly_cost = get_instance_cost_per_hour(instance_type)
    return hourly_cost * hours_per_month


def get_logging_config() -> dict:
    """Get standard logging configuration."""
    return {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            },
            'verbose': {
                'format': '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
            }
        },
        'handlers': {
            'default': {
                'level': 'INFO',
                'class': 'logging.StreamHandler',
                'formatter': 'standard'
            },
            'file': {
                'level': 'DEBUG',
                'class': 'logging.FileHandler',
                'filename': 'agentic_optimizer.log',
                'formatter': 'verbose'
            }
        },
        'loggers': {
            '': {
                'handlers': ['default', 'file'],
                'level': 'DEBUG',
                'propagate': True
            }
        }
    }
