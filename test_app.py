#!/usr/bin/env python3
"""
Quick test script to verify the Agentic Green Cloud Optimizer works
"""

import sys
import os

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

def test_imports():
    """Test that all modules can be imported"""
    try:
        print("Testing imports...")

        # Test core modules
        from agentic_green_optimizer.agent import Agent
        print("✓ Agent module imported")

        from agentic_green_optimizer.observer import Observer
        print("✓ Observer module imported")

        from agentic_green_optimizer.thinker import Thinker
        print("✓ Thinker module imported")

        from agentic_green_optimizer.planner import Planner
        print("✓ Planner module imported")

        from agentic_green_optimizer.actor import Actor
        print("✓ Actor module imported")

        from agentic_green_optimizer.verifier import Verifier
        print("✓ Verifier module imported")

        from agentic_green_optimizer.learner import Learner
        print("✓ Learner module imported")

        # Test API
        import api
        print("✓ API module imported")

        # Test dashboard
        import dashboard.app
        print("✓ Dashboard module imported")

        print("\n🎉 All imports successful!")
        return True

    except ImportError as e:
        print(f"❌ Import failed: {e}")
        return False

def test_simulation_cycle():
    """Test a complete simulation cycle"""
    try:
        print("\nTesting simulation cycle...")

        from agentic_green_optimizer.agent import Agent
        import asyncio

        async def run_test():
            agent = Agent(simulation=True)
            await agent.run_cycle()
            print("✓ Simulation cycle completed")
            return True

        # Run the async test
        result = asyncio.run(run_test())
        return result

    except Exception as e:
        print(f"❌ Simulation cycle failed: {e}")
        return False

if __name__ == "__main__":
    print("🧪 Testing Agentic Green Cloud Optimizer")
    print("=" * 50)

    success = True

    # Test imports
    if not test_imports():
        success = False

    # Test simulation
    if not test_simulation_cycle():
        success = False

    print("\n" + "=" * 50)
    if success:
        print("🎉 All tests passed! The application is working correctly.")
        print("\nTo run the application:")
        print("1. Start API: python api.py")
        print("2. Start Dashboard: streamlit run dashboard/app.py")
        print("3. Open http://localhost:8501 in your browser")
    else:
        print("❌ Some tests failed. Please check the errors above.")
        sys.exit(1)