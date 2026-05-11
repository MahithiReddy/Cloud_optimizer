#!/usr/bin/env python3
"""
ORCHESTRATOR - Main coordinator using LangChain agents

This program:
1. Creates specialized LangChain agents
2. Orchestrates them in sequence: Observer -> Thinker -> Planner -> Actor -> Verifier -> Learner
3. Runs continuous optimization cycles
4. Integrates with real AWS for actual infrastructure changes
5. Sends results to CloudWatch Logs and Metrics

Minimal code, maximum LLM intelligence!
"""

import time
import logging
import argparse
import json
import os
from datetime import datetime
from typing import Dict, Any
from dotenv import load_dotenv
from agentic_green_optimizer.agents import (
    ObserverAgent,
    ThinkerAgent,
    PlannerAgent,
    ActorAgent,
    VerifierAgent,
    LearnerAgent
)
from agentic_green_optimizer.cloudwatch_integration import CloudWatchResults

# Load credentials from .env
load_dotenv()

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class Orchestrator:
    """
    ORCHESTRATOR - Coordinates all LangChain agents
    
    Flow: Observe -> Think -> Plan -> Act -> Verify -> Learn
    """
    
    def __init__(self, simulation: bool = False):
        """Initialize all agents."""
        logger.info("Initializing Orchestrator with LangChain agents...")
        
        self.simulation = simulation
        self.cycle_count = 0
        
        #  Load action memory (shared across cycles)
        self.action_memory = self._load_action_memory()
        
        # Create agent instances
        self.observer = ObserverAgent()
        self.thinker = ThinkerAgent()
        self.planner = PlannerAgent()  # Kept for backward compat but not used in v2
        self.actor = ActorAgent()
        self.verifier = VerifierAgent()
        self.learner = LearnerAgent()
        
        # Expose actor safety settings
        self.actor.safe_mode = True  # Conservative by default
        self.actor.auto_execute = True
        
        # Initialize CloudWatch integration for logging results
        try:
            self.cloudwatch = CloudWatchResults()
            self.cloudwatch.send_infrastructure_snapshot()
            self.cloudwatch.print_cloudwatch_instructions()
        except Exception as e:
            logger.warning(f"CloudWatch integration not available: {e}")
            self.cloudwatch = None
        
        logger.info("✓ All agents initialized and ready")
        logger.info(f"  Safe Mode: ON | Auto-Execute: ON")
        logger.info(f"  Action Memory: {len(self.action_memory.get('actions', {}))} entries loaded")
    
    def _load_action_memory(self) -> Dict[str, Any]:
        """Load action memory from state_memory.json."""
        memory_file = "state_memory.json"
        try:
            if os.path.exists(memory_file):
                with open(memory_file, 'r') as f:
                    data = json.load(f)
                    logger.info(f"✓ Loaded action memory ({len(data.get('actions', {}))} entries)")
                    return data
        except Exception as e:
            logger.warning(f"Could not load memory: {e}")
        
        return {"version": 1, "last_updated": datetime.utcnow().isoformat(), "actions": {}}
    
    def run_cycle(self) -> Dict[str, Any]:
        """
        Run ONE complete optimization cycle (fully autonomous).
        
         AUTONOMOUS PIPELINE:
        1. OBSERVER: Gather real infrastructure metrics (24-hour window)
        2. THINKER:  Generate insights with threshold-based decisions
        3. ACTOR:    Execute safe actions (auto for low-risk)
        4. VERIFIER: Validate success and measure savings  
        5. LEARNER:  Store patterns for future optimization
        
        Flow is streamlined - no Planner needed, direct insight → action
        """
        self.cycle_count += 1
        logger.info("\n" + "="*80)
        logger.info(f" AUTONOMOUS CYCLE #{self.cycle_count} - STARTING")
        logger.info("="*80)
        logger.info(f"  Memory State: {len(self.action_memory.get('actions', {}))} tracked actions")
        
        cycle_results = {
            'cycle': self.cycle_count,
            'timestamp': datetime.utcnow().isoformat(),
            'stages': {},
            'total_savings': 0
        }
        
        try:
            # STAGE 1: OBSERVE (Collect Real Data)
            logger.info("\n[1/5]   OBSERVER - Gathering infrastructure data (24-hour metrics)...")
            observation = self.observer.analyze()
            instances_monitored = len(observation.get('metrics', {}))
            
            cycle_results['stages']['observation'] = {
                'status': 'complete',
                'timestamp': observation['timestamp'],
                'instances_monitored': instances_monitored,
                'metrics_available': observation.get('metrics', {})
            }
            logger.info(f"  ✓ Observed {instances_monitored} instances with real CloudWatch metrics")
            
            # STAGE 2: THINK (Generate Insights)
            logger.info("\n[2/5]  THINKER - Analyzing observations with intelligent thresholds...")
            thinking_result = self.thinker.think(observation)
            insights = thinking_result.get('insights', [])
            insight_count = len(insights)
            
            cycle_results['stages']['thinking'] = {
                'status': 'complete',
                'timestamp': thinking_result['timestamp'],
                'insights_generated': insight_count,
                'decision_method': thinking_result.get('decision_method', 'hybrid'),
                'insights': insights[:3]  # Store top 3 for reference
            }
            logger.info(f"  ✓ Generated {insight_count} insights")
            
            # If no insights, infrastructure is optimal
            if insight_count == 0:
                logger.info("  ✓ No optimization opportunities - infrastructure is optimal!")
                cycle_results['stages']['acting'] = {'status': 'skipped', 'reason': 'optimal'}
                cycle_results['stages']['verification'] = {'status': 'skipped', 'reason': 'optimal'}
            else:
                # Log insights
                for i, insight in enumerate(insights[:3], 1):
                    logger.info(f"    {i}. {insight.get('type')}: {insight.get('target', 'N/A')}")
                    logger.info(f"       └─ Risk: {insight.get('risk_level')} | Reason: {insight.get('reason', 'N/A')}")
                
                # STAGE 3: ACT (Execute Autonomous Actions)
                logger.info("\n[3/5]  ACTOR - Executing safe optimization actions...")
                logger.info(f"  Safe Mode: {'ON' if self.actor.safe_mode else 'OFF'} | Auto-Execute: {self.actor.auto_execute}")
                
                execution_result = self.actor.act(insights)
                
                executed = execution_result.get('total_executed', 0)
                skipped = len(execution_result.get('actions_skipped', []))
                failed = len(execution_result.get('actions_failed', []))
                
                cycle_results['stages']['acting'] = {
                    'status': 'complete',
                    'timestamp': execution_result['timestamp'],
                    'actions_executed': executed,
                    'actions_skipped': skipped,
                    'actions_failed': failed,
                    'execution_details': execution_result.get('execution_details', [])[:3]
                }
                
                logger.info(f"  ✓ {executed} actions executed | {skipped} skipped (high-risk) | {failed} failed")
                
                # STAGE 4: VERIFY (Validate Results)
                logger.info("\n[4/5] ✓ VERIFIER - Validating results and measuring impact...")
                verification = self.verifier.verify(execution_result, observation)
                
                savings = verification.get('estimated_savings', 0)
                
                cycle_results['stages']['verification'] = {
                    'status': verification.get('verification_status'),
                    'timestamp': verification['timestamp'],
                    'all_checks_passed': verification.get('all_passed', False),
                    'estimated_savings': savings,
                    'health_checks': len(verification.get('health_checks', []))
                }
                
                logger.info(f"  Status: {verification.get('verification_status').upper()}")
                logger.info(f"  Estimated Savings: ${savings:.2f}")
                logger.info(f"  Health Checks: {verification.get('all_passed', False)}")
                
                cycle_results['total_savings'] = savings
            
            # STAGE 5: LEARN (Store Knowledge for Future)
            logger.info("\n[5/5]  LEARNER - Storing patterns and knowledge...")
            learning_result = self.learner.learn(cycle_results)
            
            cycle_results['stages']['learning'] = {
                'status': 'complete',
                'timestamp': learning_result['timestamp'],
                'knowledge_entries': learning_result.get('knowledge_entries', 0)
            }
            logger.info(f"  ✓ Learning stored ({learning_result.get('knowledge_entries', 0)} total)")
            
            # CYCLE SUMMARY
            self._print_cycle_summary(cycle_results)
            
            # Send to CloudWatch
            if self.cloudwatch:
                try:
                    self.cloudwatch.send_optimization_results(cycle_results)
                except Exception as e:
                    logger.warning(f"Could not send to CloudWatch: {e}")
            
        except Exception as e:
            logger.error(f"Error in optimization cycle: {e}", exc_info=True)
            cycle_results['error'] = str(e)
            cycle_results['stages']['error'] = {'status': 'failed', 'message': str(e)}
        
        return cycle_results
    
    def _print_cycle_summary(self, results: Dict[str, Any]):
        """Print formatted cycle summary with key metrics."""
        logger.info("\n" + "="*80)
        logger.info(" CYCLE SUMMARY")
        logger.info("="*80)
        
        # Overall results
        logger.info(f"Cycle: {results.get('cycle')}")
        logger.info(f"Total Savings: ${results.get('total_savings', 0):.2f}")
        
        # Stage breakdown
        stages = results.get('stages', {})
        
        # Observation stage
        obs = stages.get('observation', {})
        if obs.get('status'):
            logger.info(f"\n[1]   OBSERVATION: {obs.get('status').upper()}")
            logger.info(f"    Instances monitored: {obs.get('instances_monitored', 0)}")
        
        # Thinking stage
        think = stages.get('thinking', {})
        if think.get('status'):
            logger.info(f"\n[2]  THINKING: {think.get('status').upper()}")
            logger.info(f"    Insights generated: {think.get('insights_generated', 0)}")
            logger.info(f"    Decision method: {think.get('decision_method', 'N/A')}")
        
        # Acting stage
        act = stages.get('acting', {})
        if act.get('status') != 'skipped':
            logger.info(f"\n[3]  ACTION: {act.get('status').upper()}")
            logger.info(f"    Executed: {act.get('actions_executed', 0)}")
            logger.info(f"    Skipped:  {act.get('actions_skipped', 0)}")
            logger.info(f"    Failed:   {act.get('actions_failed', 0)}")
        
        # Verification stage
        verif = stages.get('verification', {})
        if verif.get('status') != 'skipped':
            logger.info(f"\n[4]  VERIFICATION: {verif.get('status').upper()}")
            logger.info(f"    Success: {verif.get('all_checks_passed', False)}")
            logger.info(f"    Savings: ${verif.get('estimated_savings', 0):.2f}")
        
        # Learning stage
        learn = stages.get('learning', {})
        if learn.get('status'):
            logger.info(f"\n[5]  LEARNING: {learn.get('status').upper()}")
            logger.info(f"    Knowledge stored: {learn.get('knowledge_entries', 0)} entries")
        
        logger.info("\n" + "="*80)
    
    def run_continuous(self, interval_seconds: int = 300):
        """
        Run optimization cycles continuously.
        
        Args:
            interval_seconds: Time to wait between cycles (default: 5 minutes)
        """
        logger.info(f"Starting continuous optimization loop (interval: {interval_seconds}s)")
        
        try:
            while True:
                self.run_cycle()
                logger.info(f"\nNext cycle in {interval_seconds} seconds...")
                time.sleep(interval_seconds)
        except KeyboardInterrupt:
            logger.info("\nOrchestrator stopped by user (Ctrl+C)")
        except Exception as e:
            logger.error(f"Fatal error: {e}", exc_info=True)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='LangChain-based Green Cloud Optimizer',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run one cycle in simulation mode
  python -m src.main --simulation --once
  
  # Run continuous optimization with real AWS
  python -m src.main --interval 300
  
  # Run continuous optimization with custom interval
  python -m src.main --interval 600
        """
    )
    
    parser.add_argument(
        '--simulation',
        action='store_true',
        help='Run in simulation mode (fake AWS data, no real changes)'
    )
    parser.add_argument(
        '--once',
        action='store_true',
        help='Run only one cycle and exit (for testing)'
    )
    parser.add_argument(
        '--interval',
        type=int,
        default=300,
        help='Wait time between cycles in seconds (default: 300 = 5 minutes)'
    )
    
    args = parser.parse_args()
    
    logger.info("="*80)
    logger.info("AGENTIC GREEN CLOUD OPTIMIZER - LangChain Version")
    logger.info("="*80)
    
    if args.simulation:
        logger.info("  SIMULATION MODE ENABLED - Using fake data")
    else:
        logger.info(" REAL AWS MODE - Connected to actual infrastructure")
    
    # Create orchestrator
    orchestrator = Orchestrator(simulation=args.simulation)
    
    # Run
    if args.once:
        logger.info("Running one optimization cycle...")
        orchestrator.run_cycle()
    else:
        logger.info(f"Running continuous optimization (interval: {args.interval}s)...")
        orchestrator.run_continuous(interval_seconds=args.interval)


if __name__ == "__main__":
    main()