import logging
import os
from typing import Dict, Any, List
from openai import AzureOpenAI
from datetime import datetime
import json
import re

logger = logging.getLogger(__name__)

class Thinker:
    """Analyzes observations to identify optimization opportunities."""
    
    def __init__(self, simulation: bool = False):
        """Initialize the thinker."""
        self.simulation = simulation
        if not simulation:
            api_key = os.getenv('AZURE_OPENAI_API_KEY')
            endpoint = os.getenv('AZURE_OPENAI_ENDPOINT')
            if api_key and endpoint:
                self.client = AzureOpenAI(
                    api_key=api_key,
                    api_version="2024-02-01",
                    azure_endpoint=endpoint
                )
                logger.info("Azure OpenAI client initialized")
            else:
                self.client = None
                logger.warning("AZURE_OPENAI_API_KEY or AZURE_OPENAI_ENDPOINT not set - thinker will return empty insights")
        else:
            self.client = None
            logger.info("Running in simulation mode - thinker will use heuristics")
    
    def think(self, observations: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Analyze observations and generate insights."""
        logger.info("Analyzing observations")
        
        if self.simulation:
            return self._heuristic_analysis(observations)
        
        if not self.client:
            return []
        
        try:
            prompt = self._build_analysis_prompt(observations)
            deployment_name = os.getenv('AZURE_OPENAI_DEPLOYMENT_NAME', 'gpt-4o')
            
            response = self.client.chat.completions.create(
                model=deployment_name,
                messages=[
                    {"role": "system", "content": "You are an expert AWS cloud optimization consultant. Analyze the provided infrastructure data and identify specific optimization opportunities. Focus on cost reduction, performance improvement, and carbon footprint reduction. Return insights as a JSON array of objects with keys: type, target, reason, expected_savings, risk_level."},
                    {"role": "user", "content": prompt}
                ],
                max_tokens=1000,
                temperature=0.3
            )
            
            insights_text = response.choices[0].message.content
            logger.info(f"Raw LLM response: {insights_text[:200]}...")
            
            # Strip markdown code block wrapper if present
            insights_text = insights_text.strip()
            if insights_text.startswith('```json'):
                insights_text = insights_text[7:]
            if insights_text.startswith('```'):
                insights_text = insights_text[3:]
            if insights_text.endswith('```'):
                insights_text = insights_text[:-3]
            insights_text = insights_text.strip()
            
            # Try to extract JSON from the response
            try:
                insights = json.loads(insights_text)
                for insight in insights:
                    if 'expected_savings' in insight:
                        savings_text = str(insight['expected_savings'])
                        insight['expected_savings'] = self._extract_numeric_savings(savings_text)
                return insights if isinstance(insights, list) else []
            except json.JSONDecodeError:
                json_match = re.search(r'\[.*\]', insights_text, re.DOTALL)
                if json_match:
                    try:
                        insights = json.loads(json_match.group())
                        for insight in insights:
                            if 'expected_savings' in insight:
                                savings_text = str(insight['expected_savings'])
                                insight['expected_savings'] = self._extract_numeric_savings(savings_text)
                        return insights if isinstance(insights, list) else []
                    except json.JSONDecodeError:
                        pass
                
                logger.warning("LLM response not valid JSON, falling back to heuristics")
                return self._heuristic_analysis(observations)
        
        except Exception as e:
            logger.error(f"Error in LLM analysis: {e}")
            return []
    
    def _extract_numeric_savings(self, savings_text: str) -> float:
        """Extract numeric value from savings text."""
        dollar_match = re.search(r'\$([0-9.]+)', savings_text)
        if dollar_match:
            return float(dollar_match.group(1))
        
        percent_match = re.search(r'([0-9.]+)%', savings_text)
        if percent_match:
            return float(percent_match.group(1))
        
        number_match = re.search(r'([0-9.]+)', savings_text)
        if number_match:
            return float(number_match.group(1))
        
        return 0.0
    
    def _build_analysis_prompt(self, observations: Dict[str, Any]) -> str:
        """Build prompt for LLM analysis."""
        prompt = f"""
Current AWS Infrastructure State (as of {observations.get('timestamp', 'now')}):

METRICS:
{self._format_metrics(observations.get('metrics', {}))}

COSTS (last 24h):
{self._format_costs(observations.get('costs', {}))}

INFRASTRUCTURE:
{self._format_infrastructure(observations.get('infrastructure', {}))}

CARBON FOOTPRINT:
{observations.get('carbon', {})}

Please identify optimization opportunities considering:
1. Underutilized instances (CPU < 20%)
2. Over-provisioned instances (high cost for low utilization)
3. Auto-scaling inefficiencies
4. Spot instance opportunities
5. Region optimization for carbon footprint
6. Reserved instance recommendations

Return only a JSON array of insights.
"""
        return prompt
    
    def _format_metrics(self, metrics: Dict[str, Any]) -> str:
        """Format metrics for prompt."""
        if not metrics:
            return "No metrics available"
        return "\n".join([f"- {k}: {v.get('average', 'N/A'):.1f}%" for k, v in metrics.items()])
    
    def _format_costs(self, costs: Dict[str, Any]) -> str:
        """Format costs for prompt."""
        if not costs:
            return "No cost data available"
        return "\n".join([f"- {k}: ${v:.2f}" for k, v in costs.items()])
    
    def _format_infrastructure(self, infra: Dict[str, Any]) -> str:
        """Format infrastructure for prompt."""
        lines = []
        for instance in infra.get('ec2_instances', []):
            lines.append(f"- EC2 {instance['id']}: {instance['type']} in {instance['az']} ({instance['state']})")
        for asg in infra.get('auto_scaling_groups', []):
            lines.append(f"- ASG {asg['name']}: {asg['desired_capacity']}/{asg['min_size']}-{asg['max_size']}")
        for service in infra.get('ecs_services', []):
            lines.append(f"- ECS {service['service']}: {service['running_count']}/{service['desired_count']}")
        return "\n".join(lines) if lines else "No infrastructure data"
    
    def _heuristic_analysis(self, observations: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Simple heuristic analysis for simulation mode."""
        insights = []
        
        cpu_avg = observations.get('metrics', {}).get('cpu_util', {}).get('average', 50)
        # Always suggest optimization based on CPU levels
        if cpu_avg < 20:
            insights.append({
                'type': 'downsize_instance',
                'target': 'i-sim-0',
                'reason': f'Very low CPU utilization ({cpu_avg:.1f}%) - instance can be downsized',
                'expected_savings': 35.0,
                'risk_level': 'low'
            })
        elif cpu_avg < 40:
            insights.append({
                'type': 'optimize_instance_type',
                'target': 'i-sim-1',
                'reason': f'Moderate CPU utilization ({cpu_avg:.1f}%) - consider different instance type',
                'expected_savings': 25.0,
                'risk_level': 'low'
            })
        else:
            # Even at high utilization, suggest spot instances
            insights.append({
                'type': 'enable_auto_scaling',
                'target': 'main-asg',
                'reason': f'CPU at {cpu_avg:.1f}% - enable auto-scaling for cost optimization',
                'expected_savings': 15.0,
                'risk_level': 'low'
            })
        
        total_cost = sum(observations.get('costs', {}).values())
        # Always suggest cost optimization
        if total_cost > 100:
            insights.append({
                'type': 'switch_to_spot',
                'target': 'web-asg',
                'reason': f'High daily costs (${total_cost:.2f}) - spot instances can reduce by 70%',
                'expected_savings': 75.0,
                'risk_level': 'medium'
            })
        elif total_cost > 50:
            insights.append({
                'type': 'optimize_storage',
                'target': 's3-buckets',
                'reason': f'Daily costs (${total_cost:.2f}) - optimize storage classes',
                'expected_savings': 30.0,
                'risk_level': 'low'
            })
        else:
            insights.append({
                'type': 'consolidate_resources',
                'target': 'infrastructure',
                'reason': f'Current daily costs: ${total_cost:.2f} - consolidate underutilized resources',
                'expected_savings': 12.0,
                'risk_level': 'low'
            })
        
        co2 = observations.get('carbon', {}).get('estimated_co2_kg', 0)
        # Always suggest carbon optimization
        if co2 > 75:
            insights.append({
                'type': 'region_migration',
                'target': 'infrastructure',
                'reason': f'High carbon footprint ({co2:.1f}kg CO2) - migrate to greener region',
                'expected_savings': 20.0,
                'risk_level': 'high'
            })
        elif co2 > 50:
            insights.append({
                'type': 'optimize_compute',
                'target': 'ec2-instances',
                'reason': f'Carbon footprint ({co2:.1f}kg CO2) - optimize compute efficiency',
                'expected_savings': 18.0,
                'risk_level': 'low'
            })
        else:
            insights.append({
                'type': 'enable_green_metrics',
                'target': 'monitoring',
                'reason': f'Current carbon footprint: {co2:.1f}kg CO2 - track sustainability improvements',
                'expected_savings': 5.0,
                'risk_level': 'low'
            })
        
        return insights
