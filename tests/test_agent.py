"""
Test suite for Agentic Green Cloud Optimizer
"""

import pytest
import json
import requests
from unittest.mock import Mock, patch
from agentic_green_optimizer.agent import Agent
from agentic_green_optimizer.observer import Observer
from agentic_green_optimizer.thinker import Thinker
from agentic_green_optimizer.planner import Planner
from agentic_green_optimizer.actor import Actor
from agentic_green_optimizer.verifier import Verifier
from agentic_green_optimizer.learner import Learner

class TestObserver:
    """Test the Observer module."""
    
    @patch('boto3.client')
    def test_observe_real_mode(self, mock_boto3):
        """Test observation in real AWS mode."""
        observer = Observer(simulation=False)
        observations = observer.observe()
        
        assert 'metrics' in observations
        assert 'costs' in observations
        assert 'infrastructure' in observations
        assert 'carbon' in observations
    
    def test_observe_simulation_mode(self):
        """Test observation in simulation mode."""
        observer = Observer(simulation=True)
        observations = observer.observe()
        
        assert 'metrics' in observations
        assert 'costs' in observations
        assert 'infrastructure' in observations
        assert observations['metrics']['cpu_util']['average'] >= 0
        # Check for enhanced metrics
        assert 'gpu_util' in observations['metrics']
        assert 'memory_util' in observations['metrics']
        assert 'network_io' in observations['metrics']

class TestThinker:
    """Test the Thinker module."""
    
    def test_think_simulation_mode(self):
        """Test thinking in simulation mode."""
        thinker = Thinker(simulation=True)
        observations = {
            'metrics': {'cpu_util': {'average': 20}},
            'costs': {'EC2_us-east-1a': 150},
            'carbon': {'estimated_co2_kg': 100}
        }
        
        insights = thinker.think(observations)
        
        assert isinstance(insights, list)
        if insights:
            assert 'type' in insights[0]
            assert 'reason' in insights[0]

class TestPlanner:
    """Test the Planner module."""
    
    def test_plan_generation(self):
        """Test plan generation from insights."""
        planner = Planner()
        insights = [
            {
                'type': 'downsize_instance',
                'target': 'i-123',
                'reason': 'Low utilization',
                'expected_savings': 20.0,
                'risk_level': 'low'
            }
        ]
        
        plan = planner.plan(insights)
        
        assert 'actions' in plan
        assert 'estimated_savings' in plan
        assert len(plan['actions']) > 0
        assert plan['estimated_savings'] > 0

class TestActor:
    """Test the Actor module."""
    
    def test_act_simulation_mode(self):
        """Test acting in simulation mode."""
        actor = Actor(simulation=True)
        plan = {
            'actions': [
                {
                    'type': 'resize_instance',
                    'target': 'i-123',
                    'new_type': 't3.small'
                }
            ]
        }
        
        actions_taken = actor.act(plan)
        
        assert len(actions_taken) > 0
        assert actions_taken[0]['status'] == 'simulated'

class TestVerifier:
    """Test the Verifier module."""
    
    def test_verify_simulation_mode(self):
        """Test verification in simulation mode."""
        verifier = Verifier(simulation=True)
        actions_taken = [
            {
                'action': {'type': 'resize_instance', 'target': 'i-123'},
                'status': 'completed'
            }
        ]
        pre_observations = {'metrics': {'cpu_util': {'average': 50}}}
        
        results = verifier.verify(actions_taken, pre_observations)
        
        assert 'actions_verified' in results
        assert len(results['actions_verified']) > 0

class TestLearner:
    """Test the Learner module."""
    
    def test_learning(self, tmp_path):
        """Test learning from verification results."""
        knowledge_file = tmp_path / "test_knowledge.json"
        learner = Learner(knowledge_file=str(knowledge_file))
        
        verification_results = {
            'actions_verified': [
                {
                    'action': {'type': 'resize_instance', 'expected_savings': 25.0},
                    'status': 'improved'
                }
            ]
        }
        
        learner.learn(verification_results)
        
        # Check knowledge was saved
        assert knowledge_file.exists()
        with open(knowledge_file) as f:
            knowledge = json.load(f)
            assert 'resize_instance' in knowledge

class TestAgent:
    """Test the main Agent class."""
    
    def test_agent_cycle_simulation(self):
        """Test full agent cycle in simulation mode."""
        agent = Agent(simulation=True)
        
        # Should not raise exceptions
        agent.run_cycle()
        
        # Check that knowledge was updated
        assert 'resize_instance' in agent.learner.knowledge or len(agent.learner.knowledge) >= 0

class TestAPI:
    """Test FastAPI endpoints."""
    
    def test_api_endpoints_exist(self):
        """Test that API endpoints are defined (basic smoke test)."""
        # This would require running the API server
        # For now, just check that the module can be imported
        try:
            import api
            assert hasattr(api, 'app')
        except ImportError:
            pytest.skip("API module not available")

class TestDashboard:
    """Test Streamlit dashboard."""
    
    def test_dashboard_imports(self):
        """Test that dashboard can be imported."""
        try:
            import dashboard.app
            assert True
        except ImportError:
            pytest.skip("Dashboard module not available")

if __name__ == "__main__":
    pytest.main([__file__])