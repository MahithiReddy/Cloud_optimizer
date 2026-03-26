"""
Planner Module

Generates action plans based on insights from the thinker.
"""

import logging
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class Planner:
    """Plans optimization actions."""
    
    def __init__(self):
        """Initialize the planner."""
        pass
    
    def plan(self, insights: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate an action plan."""
        logger.info("Generating action plan")
        
        plan = {
            'actions': [],
            'estimated_savings': 0.0,
            'risk_assessment': 'low',
            'rollback_plan': []
        }
        
        for insight in insights:
            action = self._insight_to_action(insight)
            if action:
                plan['actions'].append(action)
                plan['estimated_savings'] += insight.get('expected_savings', 0)
                
                # Update risk assessment
                risk = insight.get('risk_level', 'low')
                if risk == 'high':
                    plan['risk_assessment'] = 'high'
                elif risk == 'medium' and plan['risk_assessment'] == 'low':
                    plan['risk_assessment'] = 'medium'
                
                # Add rollback plan
                rollback = self._create_rollback(action)
                if rollback:
                    plan['rollback_plan'].append(rollback)
        
        # Sort actions by risk (low risk first)
        plan['actions'].sort(key=lambda x: self._risk_priority(x.get('risk', 'low')))
        
        logger.info(f"Plan generated: {len(plan['actions'])} actions, ${plan['estimated_savings']:.2f} savings")
        return plan
    
    def _insight_to_action(self, insight: Dict[str, Any]) -> Dict[str, Any]:
        """Convert insight to actionable plan item."""
        action_type = insight.get('type')
        target = insight.get('target')
        
        if action_type == 'downsize_instance':
            return {
                'type': 'resize_instance',
                'target': target,
                'new_type': self._suggest_smaller_type(target),
                'reason': insight.get('reason'),
                'expected_savings': insight.get('expected_savings', 0),
                'risk': insight.get('risk_level', 'low')
            }
        elif action_type == 'switch_to_spot':
            return {
                'type': 'modify_asg',
                'target': target,
                'use_spot': True,
                'reason': insight.get('reason'),
                'expected_savings': insight.get('expected_savings', 0),
                'risk': insight.get('risk_level', 'medium')
            }
        elif action_type == 'region_migration':
            return {
                'type': 'migrate_region',
                'target': target,
                'new_region': self._suggest_greener_region(),
                'reason': insight.get('reason'),
                'expected_savings': insight.get('expected_savings', 0),
                'risk': insight.get('risk_level', 'high')
            }
        elif action_type == 'scale_down':
            return {
                'type': 'scale_asg',
                'target': target,
                'new_desired': max(1, self._get_current_desired(target) - 1),
                'reason': insight.get('reason'),
                'expected_savings': insight.get('expected_savings', 0),
                'risk': insight.get('risk_level', 'medium')
            }
        else:
            # Generic optimization action for all other insight types
            return {
                'type': action_type,
                'target': target,
                'reason': insight.get('reason'),
                'expected_savings': insight.get('expected_savings', 0),
                'risk': insight.get('risk_level', 'low'),
                'status': 'optimization_identified'
            }
    
    def _suggest_smaller_type(self, instance_id: str) -> str:
        """Suggest a smaller instance type (placeholder logic)."""
        # In real implementation, query current type and suggest smaller
        return 't3.small'  # Placeholder
    
    def _suggest_greener_region(self) -> str:
        """Suggest a region with lower carbon intensity."""
        # Based on AWS region carbon data
        return 'us-west-2'  # Oregon has good renewable mix
    
    def _get_current_desired(self, asg_name: str) -> int:
        """Get current desired capacity (placeholder)."""
        return 3  # Placeholder
    
    def _create_rollback(self, action: Dict[str, Any]) -> Dict[str, Any]:
        """Create rollback plan for an action."""
        action_type = action.get('type')
        
        if action_type == 'resize_instance':
            return {
                'action': 'resize_instance',
                'target': action['target'],
                'new_type': action.get('old_type', 't3.medium'),  # Would store old type
                'reason': 'Rollback optimization'
            }
        elif action_type == 'modify_asg':
            return {
                'action': 'modify_asg',
                'target': action['target'],
                'use_spot': False,
                'reason': 'Rollback to on-demand'
            }
        elif action_type == 'scale_asg':
            return {
                'action': 'scale_asg',
                'target': action['target'],
                'new_desired': action.get('old_desired', 3),
                'reason': 'Rollback scaling'
            }
        
        return None
    
    def _risk_priority(self, risk: str) -> int:
        """Get priority order for risk levels (lower number = higher priority)."""
        priorities = {'low': 0, 'medium': 1, 'high': 2}
        return priorities.get(risk, 1)