#!/usr/bin/env python3
"""
Agentic Green Cloud Optimizer on AWS

An autonomous AI agent that continuously monitors AWS infrastructure
and optimizes for cost and energy efficiency while maintaining performance.
"""

import time
import logging
import argparse
from dotenv import load_dotenv
from agentic_green_optimizer.agent import Agent

# Load environment variables from .env file
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def main():
    """Main entry point for the agent."""
    parser = argparse.ArgumentParser(description='Agentic Green Cloud Optimizer')
    parser.add_argument('--simulation', action='store_true', help='Run in simulation mode')
    parser.add_argument('--interval', type=int, default=300, help='Loop interval in seconds (default: 300)')
    args = parser.parse_args()

    logging.info("Starting Agentic Green Cloud Optimizer")
    if args.simulation:
        logging.info("Running in SIMULATION mode")

    agent = Agent(simulation=args.simulation)

    while True:
        try:
            agent.run_cycle()
            logging.info(f"Sleeping for {args.interval} seconds")
            time.sleep(args.interval)
        except KeyboardInterrupt:
            logging.info("Agent stopped by user")
            break
        except Exception as e:
            logging.error(f"Error in agent cycle: {e}")
            time.sleep(60)  # Wait before retrying

if __name__ == "__main__":
    main()