"""
AWS TOOLS - Centralized exports for all LangChain tools

All @tool decorated functions are exported here for easy access by agents.
"""

# Observer Tools
from .aws_observer_tools import (
    get_infrastructure_state,
    get_metrics,
    get_costs,
    estimate_carbon_footprint
)

# Actor Tools
from .aws_actor_tools import (
    resize_instance,
    adjust_autoscaling_group,
    terminate_idle_instance,
    purchase_reserved_instances
)

# Verifier Tools
from .aws_verifier_tools import (
    verify_instance_health,
    compare_metrics
)

# Utilities
from .utils import (
    get_vcpu_count,
    get_instance_cost_per_hour,
    calculate_monthly_cost,
    CARBON_INTENSITY_BY_REGION,
    INSTANCE_TYPE_VCPU_MAP
)

__all__ = [
    # Observer Tools
    'get_infrastructure_state',
    'get_metrics',
    'get_costs',
    'estimate_carbon_footprint',
    
    # Actor Tools
    'resize_instance',
    'adjust_autoscaling_group',
    'terminate_idle_instance',
    'purchase_reserved_instances',
    
    # Verifier Tools
    'verify_instance_health',
    'compare_metrics',
    
    # Utilities
    'get_vcpu_count',
    'get_instance_cost_per_hour',
    'calculate_monthly_cost',
    'CARBON_INTENSITY_BY_REGION',
    'INSTANCE_TYPE_VCPU_MAP'
]
