"""
Agentic Green Cloud Optimizer - Core Agent Module

This module contains the main Agent class that implements the OODA loop:
Observe -> Think -> Plan -> Act -> Verify -> Learn
"""

import logging
from .observer import Observer
from .thinker import Thinker
from .planner import Planner
from .actor import Actor
from .verifier import Verifier
from .learner import Learner
from .visualizer import Visualizer

logger = logging.getLogger(__name__)

class Agent:
    """Main agent class implementing the optimization loop."""
    
    def __init__(self, simulation=False):
        """Initialize the agent with all components."""
        self.simulation = simulation
        self.observer = Observer(simulation=simulation)
        self.thinker = Thinker(simulation=simulation)
        self.planner = Planner()
        self.actor = Actor(simulation=simulation)
        self.verifier = Verifier(simulation=simulation)
        self.learner = Learner()
        self.visualizer = Visualizer()
        self.last_actions_taken = []  # Initialize to empty list
        
        logger.info(f"Agent initialized (simulation={simulation})")
    
    async def run_cycle(self):
        """Run one complete optimization cycle asynchronously."""
        logger.info("Starting optimization cycle")

        # Observe
        observations = self.observer.observe()

        # Think
        insights = self.thinker.think(observations)

        # Plan
        if insights:
            plan = self.planner.plan(insights)

            # Act
            actions_taken = self.actor.act(plan)
            self.last_actions_taken = actions_taken  # Store for API access

            # Verify (now async)
            verification_results = await self.verifier.verify(actions_taken, observations)

            # Learn
            self.learner.learn(verification_results)

            # Visualize
            self.visualizer.visualize_cycle(observations, actions_taken, verification_results)
        else:
            logger.info("No optimization opportunities found")
            self.last_actions_taken = []

        logger.info("Optimization cycle completed")