"""
VISUALIZER - The report creator

This module generates graphs and reports showing:
- Before vs After performance
- Cost savings achieved
- Each action's impact

Like creating a presentation for stakeholders!
"""

import logging
import matplotlib.pyplot as plt  # For graphs
import plotly.graph_objects as go  # For interactive graphs
from plotly.subplots import make_subplots
import pandas as pd
from typing import Dict, Any, List
from datetime import datetime

logger = logging.getLogger(__name__)

class Visualizer:
    """Creates visualizations of optimization cycles."""
    
    def __init__(self):
        """Initialize the visualizer."""
        pass
    
    def visualize_cycle(self, observations: Dict[str, Any], actions_taken: List[Dict[str, Any]], 
                       verification_results: Dict[str, Any]):
        """Create visualizations for one optimization cycle.
        
        Args:
            observations: Data BEFORE optimization
            actions_taken: What we did
            verification_results: What happened AFTER
        """
        logger.info("Creating visualizations of optimization results")
        
        try:
            # Create different types of graphs
            self._create_metrics_plot(observations, verification_results)
            self._create_cost_savings_plot(actions_taken)
            self._create_performance_impact_plot(verification_results)
            self._generate_report(observations, actions_taken, verification_results)
        except Exception as e:
            logger.error(f"Failed to generate visualizations: {e}")
    
    def _create_metrics_plot(self, observations: Dict[str, Any], verification_results: Dict[str, Any]):
        """Create plot of metrics before/after optimization."""
        fig = make_subplots(rows=1, cols=2, subplot_titles=('CPU Utilization', 'Cost Breakdown'))
        
        # CPU metrics
        metrics = observations.get('metrics', {})
        if 'cpu_util' in metrics:
            cpu_data = metrics['cpu_util']
            fig.add_trace(
                go.Scatter(x=cpu_data.get('timestamps', []), y=[cpu_data.get('average', 0)] * len(cpu_data.get('timestamps', [])), 
                          mode='lines', name='CPU Before'),
                row=1, col=1
            )
        
        # Add post-optimization metrics if available
        for verification in verification_results.get('actions_verified', []):
            if 'metrics_after' in verification:
                post_cpu = verification['metrics_after'].get('cpu_util')
                if post_cpu:
                    fig.add_trace(
                        go.Scatter(x=[datetime.utcnow()], y=[post_cpu], mode='markers', 
                                  name='CPU After', marker=dict(color='red')),
                        row=1, col=1
                    )
        
        # Cost breakdown
        costs = observations.get('costs', {})
        if costs:
            fig.add_trace(
                go.Pie(labels=list(costs.keys()), values=list(costs.values()), name='Costs'),
                row=1, col=2
            )
        
        fig.update_layout(title_text="Optimization Cycle Metrics")
        fig.write_html("optimization_metrics.html")
        logger.info("Saved metrics plot to optimization_metrics.html")
    
    def _create_cost_savings_plot(self, actions_taken: List[Dict[str, Any]]):
        """Create plot of expected cost savings."""
        if not actions_taken:
            return
        
        actions_df = pd.DataFrame([
            {
                'action_type': action.get('action', {}).get('type', 'unknown'),
                'savings': action.get('action', {}).get('expected_savings', 0),
                'risk': action.get('action', {}).get('risk', 'low')
            }
            for action in actions_taken
        ])
        
        fig = go.Figure()
        
        for risk_level in ['low', 'medium', 'high']:
            risk_data = actions_df[actions_df['risk'] == risk_level]
            fig.add_trace(go.Bar(
                x=risk_data['action_type'],
                y=risk_data['savings'],
                name=f'{risk_level.title()} Risk',
                marker_color={'low': 'green', 'medium': 'yellow', 'high': 'red'}[risk_level]
            ))
        
        fig.update_layout(
            title="Expected Cost Savings by Action Type",
            xaxis_title="Action Type",
            yaxis_title="Expected Savings ($)",
            barmode='stack'
        )
        
        fig.write_html("cost_savings.html")
        logger.info("Saved cost savings plot to cost_savings.html")
    
    def _create_performance_impact_plot(self, verification_results: Dict[str, Any]):
        """Create plot of performance impact."""
        verifications = verification_results.get('actions_verified', [])
        if not verifications:
            return
        
        status_counts = {}
        for v in verifications:
            status = v.get('status', 'unknown')
            status_counts[status] = status_counts.get(status, 0) + 1
        
        fig = go.Figure(data=[
            go.Pie(labels=list(status_counts.keys()), values=list(status_counts.values()),
                  marker_colors=['green', 'yellow', 'red', 'gray'])
        ])
        
        fig.update_layout(title="Performance Impact Distribution")
        fig.write_html("performance_impact.html")
        logger.info("Saved performance impact plot to performance_impact.html")
    
    def _generate_report(self, observations: Dict[str, Any], actions_taken: List[Dict[str, Any]], 
                        verification_results: Dict[str, Any]):
        """Generate a text report of the optimization cycle."""
        report = f"""
# Agentic Green Cloud Optimizer - Cycle Report
Generated: {datetime.utcnow().isoformat()}

## Observations
- Timestamp: {observations.get('timestamp', 'N/A')}
- CPU Utilization: {observations.get('metrics', {}).get('cpu_util', {}).get('average', 'N/A'):.1f}%
- Total Costs: ${sum(observations.get('costs', {}).values()):.2f}
- Carbon Footprint: {observations.get('carbon', {}).get('estimated_co2_kg', 'N/A')} kg CO2

## Actions Taken
"""
        
        total_savings = 0
        for i, action in enumerate(actions_taken, 1):
            action_detail = action.get('action', {})
            report += f"{i}. {action_detail.get('type', 'unknown')} on {action_detail.get('target', 'unknown')}\n"
            report += f"   - Reason: {action_detail.get('reason', 'N/A')}\n"
            report += f"   - Expected Savings: ${action_detail.get('expected_savings', 0):.2f}\n"
            report += f"   - Risk: {action_detail.get('risk', 'low')}\n"
            total_savings += action_detail.get('expected_savings', 0)
        
        report += f"\n## Results\n"
        report += f"- Total Expected Savings: ${total_savings:.2f}\n"
        report += f"- Performance Impact: {verification_results.get('performance_impact', 'unknown')}\n"
        report += f"- Rollbacks Needed: {verification_results.get('rollback_needed', False)}\n"
        
        with open("optimization_report.md", "w") as f:
            f.write(report)
        
        logger.info("Saved optimization report to optimization_report.md")