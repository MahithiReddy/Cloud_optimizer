"""
Agentic Green Cloud Optimizer - LangChain Agents Version

Minimal code, maximum LLM intelligence!
"""

from .agents import (
    ObserverAgent,
    ThinkerAgent,
    PlannerAgent,
    ActorAgent,
    VerifierAgent,
    LearnerAgent
)

from .tools import (
    # Observer tools
    get_infrastructure_state,
    get_metrics,
    get_costs,
    estimate_carbon_footprint,
    # Actor tools
    resize_instance,
    adjust_autoscaling_group,
    terminate_idle_instance,
    purchase_reserved_instances,
    # Verifier tools
    verify_instance_health,
    compare_metrics,
    # Utilities
    get_vcpu_count,
    get_instance_cost_per_hour,
    calculate_monthly_cost
)

__all__ = [
    # Agents
    'ObserverAgent',
    'ThinkerAgent',
    'PlannerAgent',
    'ActorAgent',
    'VerifierAgent',
    'LearnerAgent',
    # Tools
    'get_infrastructure_state',
    'get_metrics',
    'get_costs',
    'estimate_carbon_footprint',
    'resize_instance',
    'adjust_autoscaling_group',
    'terminate_idle_instance',
    'purchase_reserved_instances',
    'verify_instance_health',
    'compare_metrics',
    'get_vcpu_count',
    'get_instance_cost_per_hour',
    'calculate_monthly_cost'
]

__version__ = '2.0.0'
__description__ = 'LangChain-based Green Cloud Optimizer with AWS Integration'

__all__ = [
    # Agents
    'ObserverAgent',
    'ThinkerAgent',
    'PlannerAgent',
    'ActorAgent',
    'VerifierAgent',
    'LearnerAgent',
    # Tools
    'get_infrastructure_state',
    'get_metrics',
    'get_costs',
    'estimate_carbon_footprint',
    'resize_instance',
    'adjust_autoscaling_group',
    'terminate_idle_instance',
    'purchase_reserved_instances',
    'verify_instance_health',
    'compare_metrics'
]

__version__ = '2.0.0'
__description__ = 'LangChain-based Green Cloud Optimizer with AWS Integration'
