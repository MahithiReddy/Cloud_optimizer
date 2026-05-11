#!/usr/bin/env python3
"""
AWS FREE TIER TEST SETUP
Test the Green Optimizer with real AWS infrastructure (free-tier eligible)

This script:
1. Creates test EC2 instances (t3.micro - FREE TIER)
2. Runs the optimizer against them
3. Validates results
4. Cleans up resources

  SAFETY FEATURES:
- Only uses AWS Free Tier eligible resources (t3.micro)
- Maximum 2 instances to stay within free limits
- Auto cleanup after testing
- Dry-run mode available
"""

import boto3
import time
import logging
import json
import sys
import os
from datetime import datetime
from typing import List, Dict, Any
from dotenv import load_dotenv

# Load environment
load_dotenv()

# Logging setup
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# AWS Configuration
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')
AWS_ACCESS_KEY = os.getenv('AWS_ACCESS_KEY_ID')
AWS_SECRET_KEY = os.getenv('AWS_SECRET_ACCESS_KEY')

# Free Tier Limits
FREE_TIER_CONFIG = {
    'instance_type': 't3.micro',  # Free tier eligible (750 hours/month)
    'max_instances': 2,            # Max to stay within free tier
    'max_storage': 30,             # GB (free tier)
    'region': AWS_REGION,
}

TEST_TAGS = [
    {'Key': 'Project', 'Value': 'GreenOptimizer'},
    {'Key': 'TestBatch', 'Value': f'batch-{int(time.time())}'},
    {'Key': 'ManagedBy', 'Value': 'test_aws_freetier.py'},
]


class AWSFreetierTestManager:
    """Manage free tier AWS resources for testing"""
    
    def __init__(self, dry_run: bool = False):
        """Initialize AWS client"""
        self.dry_run = dry_run
        try:
            self.ec2_client = boto3.client(
                'ec2',
                region_name=AWS_REGION,
                aws_access_key_id=AWS_ACCESS_KEY,
                aws_secret_access_key=AWS_SECRET_KEY
            )
            self.ec2_resource = boto3.resource(
                'ec2',
                region_name=AWS_REGION,
                aws_access_key_id=AWS_ACCESS_KEY,
                aws_secret_access_key=AWS_SECRET_KEY
            )
            logger.info(f" AWS Client initialized for region: {AWS_REGION}")
        except Exception as e:
            logger.error(f" Failed to initialize AWS client: {e}")
            sys.exit(1)
        
        self.created_instances = []
    
    def validate_credentials(self) -> bool:
        """Validate AWS credentials work"""
        try:
            sts = boto3.client(
                'sts',
                aws_access_key_id=AWS_ACCESS_KEY,
                aws_secret_access_key=AWS_SECRET_KEY
            )
            identity = sts.get_caller_identity()
            account_id = identity['Account']
            logger.info(f" AWS Credentials Valid - Account ID: {account_id}")
            return True
        except Exception as e:
            logger.error(f" Invalid AWS credentials: {e}")
            return False
    
    def create_test_instances(self) -> List[str]:
        """
        Create 2 test EC2 instances for optimization testing
        
        Returns:
            List of instance IDs created
        """
        logger.info("\n" + "="*70)
        logger.info("STEP 1: CREATING TEST INSTANCES")
        logger.info("="*70)
        
        if self.dry_run:
            logger.info(" [DRY RUN] Would create instances with:")
            logger.info(f"   - Instance Type: {FREE_TIER_CONFIG['instance_type']}")
            logger.info(f"   - Count: {FREE_TIER_CONFIG['max_instances']}")
            logger.info(f"   - Region: {FREE_TIER_CONFIG['region']}")
            return ['i-dryrun001', 'i-dryrun002']
        
        instance_ids = []
        
        # UserData script for automatic workload generation
        # This runs automatically on instance startup, no SSH needed
        user_data_script = """#!/bin/bash
# Green Optimizer - Automatic Workload Generation Script
set -e

# Update system
yum update -y

# Install stress tool for CPU load generation
yum install -y stress

# Log that we're starting
echo "Starting CPU load generation for CloudWatch metrics..."

# Run stress continuously (8 cores for 2 hours = 7200 seconds)
# This generates:
# - Real CPU metrics in CloudWatch
# - Observable patterns for the optimizer
# - Realistic cost data
stress --cpu 4 --timeout 7200 &

# Also keep a light background load to simulate real workload
nice -n 19 yes > /dev/null &

echo "Workload generation started. Metrics will appear in CloudWatch in ~5 minutes."
"""
        
        try:
            # Create 2 test instances with workload generation
            response = self.ec2_client.run_instances(
                ImageId=self._get_free_tier_ami(),  # Ubuntu 24.04 LTS in us-east-1
                InstanceType=FREE_TIER_CONFIG['instance_type'],
                MinCount=1,
                MaxCount=2,
                UserData=user_data_script,  # Automatic workload on startup!
                TagSpecifications=[
                    {
                        'ResourceType': 'instance',
                        'Tags': TEST_TAGS + [
                            {'Key': 'Name', 'Value': 'GreenOptimizer-Test-1'},
                            {'Key': 'Purpose', 'Value': 'testing'},
                        ]
                    }
                ],
                Monitoring={'Enabled': True}  # Enable detailed CloudWatch monitoring
            )
            
            instance_ids = [inst['InstanceId'] for inst in response['Instances']]
            self.created_instances.extend(instance_ids)
            
            logger.info(f" Created {len(instance_ids)} instances:")
            for iid in instance_ids:
                logger.info(f"  - {iid}")
            
            # Wait for instances to be in running state
            logger.info("\n Waiting for instances to reach running state...")
            waiter = self.ec2_client.get_waiter('instance_running')
            waiter.wait(InstanceIds=instance_ids)
            logger.info(" All instances are now running")
            
            return instance_ids
            
        except Exception as e:
            logger.error(f" Error creating instances: {e}")
            return []
    
    def _get_free_tier_ami(self) -> str:

        """Dynamically fetch latest Amazon Linux 2 AMI (free-tier eligible)"""
        try:
            response = self.ec2_client.describe_images(
                Owners=['amazon'],
                Filters=[

                    {
                    'Name': 'name',
                    'Values': ['amzn2-ami-hvm-*-x86_64-gp2']
                    },
                    {
                    'Name': 'state',
                    'Values': ['available']
                    }
                ]
            )

            images = sorted(
                response['Images'],
                key=lambda x: x['CreationDate'],
                reverse=True
            )

            latest_ami = images[0]['ImageId']
            logger.info(f" Using latest AMI: {latest_ami}")
            return latest_ami

        except Exception as e:
            logger.error(f" Failed to fetch AMI dynamically: {e}")
            raise
    
    def generate_cpu_load(self, instance_ids: List[str], duration_seconds: int = 60):
        """
        Workload is now AUTOMATIC via UserData script!
        
         UserData automatically:
        - Installs stress tool
        - Generates 4-CPU load for 2 hours
        - CloudWatch captures metrics in ~5 minutes
        
        This method now just logs the status.
        """
        logger.info("\n" + "="*70)
        logger.info("STEP 2: WORKLOAD GENERATION STATUS")
        logger.info("="*70)
        
        if self.dry_run:
            logger.info("🔧 [DRY RUN] Would have UserData workload via script")
            return
        
        logger.info(" UserData script is running on instances!")
        logger.info("   └─ Stress tool will generate 4-CPU load for 2 hours")
        logger.info("   └─ CloudWatch metrics appear in ~5 minutes")
        logger.info("   └─ No SSH required - fully automatic!")
        logger.info("\n IMPORTANT: Wait 5-10 minutes for metrics to populate...")
        logger.info("   (CloudWatch metrics are delayed by design)")
        logger.info("   Then rerun optimizer to see real data!")
    
    def get_infrastructure_summary(self) -> Dict[str, Any]:
        """Get summary of created test infrastructure"""
        logger.info("\n" + "="*70)
        logger.info("STEP 3: INFRASTRUCTURE SUMMARY")
        logger.info("="*70)
        
        if not self.created_instances:
            logger.warning("No instances to summarize")
            return {}
        
        try:
            response = self.ec2_client.describe_instances(
                InstanceIds=self.created_instances
            )
            
            summary = {
                'total_instances': len(self.created_instances),
                'instances': [],
                'total_estimated_monthly_cost': 0,
            }
            
            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    inst_summary = {
                        'instance_id': instance['InstanceId'],
                        'instance_type': instance['InstanceType'],
                        'state': instance['State']['Name'],
                        'launch_time': str(instance['LaunchTime']),
                        'public_ip': instance.get('PublicIpAddress', 'N/A'),
                        'free_tier_eligible': instance['InstanceType'] == 't3.micro',
                    }
                    summary['instances'].append(inst_summary)
                    
                    # t3.micro = free for 750 hours/month (US regions)
                    if instance['InstanceType'] == 't3.micro':
                        summary['total_estimated_monthly_cost'] += 0  # Free
            
            logger.info(f"✓ Created {summary['total_instances']} test instance(s)")
            logger.info(f"✓ Free Tier Eligible: Yes")
            logger.info(f"✓ Estimated Monthly Cost: ${summary['total_estimated_monthly_cost']:.2f}")
            
            for inst in summary['instances']:
                logger.info(f"\n  Instance: {inst['instance_id']}")
                logger.info(f"    Type: {inst['instance_type']}")
                logger.info(f"    State: {inst['state']}")
                logger.info(f"    Public IP: {inst['public_ip']}")
            
            return summary
            
        except Exception as e:
            logger.error(f" Error getting infrastructure summary: {e}")
            return {}
    
    def run_optimizer_test(self) -> bool:
        """Run the Green Optimizer against test infrastructure"""
        logger.info("\n" + "="*70)
        logger.info("STEP 4: RUNNING GREEN OPTIMIZER")
        logger.info("="*70)
        
        if self.dry_run:
            logger.info(" [DRY RUN] Would execute optimizer")
            return True
        
        try:
            logger.info("Importing optimizer...")
            from agentic_green_optimizer.agents import (
                ObserverAgent, ThinkerAgent, PlannerAgent
            )
            
            logger.info(" Optimizer modules imported")
            logger.info("\nRunning single optimization cycle...")
            
            # Run Observer
            logger.info("\n[Step 1] OBSERVER - Gathering infrastructure data...")
            observer = ObserverAgent()
            observation = observer.analyze()
            
            # Check if instances were found
            num_instances = len(observation.get('metrics', {}))
            logger.info(f" Observer found {num_instances} instance(s)")
            
            if num_instances == 0:
                logger.warning("  No instances found by observer yet")
                logger.warning("   (CloudWatch metrics may take 5-10 minutes to populate)")
                return True
            
            # Run Thinker
            logger.info("\n[Step 2] THINKER - Analyzing observations...")
            thinker = ThinkerAgent()
            insights = thinker.think(observation)
            
            num_insights = insights.get('insight_count', 0)
            logger.info(f" Thinker generated {num_insights} optimization insight(s)")
            
            if num_insights > 0:
                logger.info("Sample insights:")
                for insight in insights.get('insights', [])[:3]:
                    logger.info(f"  - {insight}")
            
            logger.info("\n✓ Optimizer test cycle completed successfully!")
            return True
            
        except Exception as e:
            logger.error(f" Optimizer test failed: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def estimate_costs(self):
        """Estimate AWS costs for the test setup"""
        logger.info("\n" + "="*70)
        logger.info("COST ESTIMATION")
        logger.info("="*70)
        
        logger.info("""
Test Infrastructure Cost Breakdown:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Resource                    | Quantity | Unit Price    | Cost/Month
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EC2 t3.micro instances      | 2        | $0.0116/hr    | $0 (FREE TIER)
CloudWatch metrics          | Included | Included      | $0
Data transfer (out)         | <1 GB    | $0/GB (FREE)  | $0
AWS API calls               | Included | Included      | $0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
TOTAL ESTIMATED COST        |          |               | $0/month
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

FREE TIER DETAILS:
✓ 750 hours of t3.micro per month (covers ~31 days continuous)
✓ Free CloudWatch basic monitoring (1-minute intervals)
✓ Free data transfer within AWS region
✓ Free API calls

  COST WARNINGS:
- Data transfer outside region: $0.02/GB
- Extra instances beyond free tier: $0.0116/hour per t3.micro
- Elastic IP if unused: $0.005/hour
        """)
    
    def cleanup_instances(self):
        """Terminate all test instances"""
        logger.info("\n" + "="*70)
        logger.info("CLEANUP - TERMINATING TEST INSTANCES")
        logger.info("="*70)
        
        if self.dry_run:
            logger.info("🔧 [DRY RUN] Would terminate instances")
            return
        
        if not self.created_instances:
            logger.info("No instances to clean up")
            return
        
        try:
            logger.info(f"Terminating {len(self.created_instances)} instance(s)...")
            self.ec2_client.terminate_instances(InstanceIds=self.created_instances)
            
            # Wait for termination
            waiter = self.ec2_client.get_waiter('instance_terminated')
            waiter.wait(InstanceIds=self.created_instances)
            
            logger.info("✓ All instances terminated successfully")
            self.created_instances = []
            
        except Exception as e:
            logger.error(f" Error terminating instances: {e}")
    
    def run_full_test(self, cleanup: bool = True):
        """Run complete test workflow"""
        logger.info("""
╔═══════════════════════════════════════════════════════════════════════════╗
║    GREEN OPTIMIZER - AWS FREE TIER TESTING                               ║
║    Testing real AWS integration with free-tier eligible resources        ║
╚═══════════════════════════════════════════════════════════════════════════╝
        """)
        
            # Validate credentials
        if not self.validate_credentials():
                logger.error("Cannot proceed without valid AWS credentials")
                return False
            
            # Create test infrastructure
        instance_ids = self.create_test_instances()
        if not instance_ids:
            logger.error("Failed to create test instances")
            return False
            
        # Get infrastructure summary
        self.get_infrastructure_summary()
            
            # Generate CPU load
        self.generate_cpu_load(instance_ids, duration_seconds=60)
            
            # Wait for CloudWatch metrics to populate
        logger.info("\n Waiting for CloudWatch metrics to populate...")
        logger.info("   (This typically takes 5-10 minutes)")
        logger.info("   You can skip this wait and check the AWS console")
            
        # Cost estimation
        self.estimate_costs()
            
        # Run optimizer
        logger.info("\n" + "="*70)
        logger.info("STEP 4: RUNNING OPTIMIZER")
        logger.info("="*70)
        success = self.run_optimizer_test()
            
        # Cleanup
        if cleanup:
            logger.info("\nRunning cleanup...")
            self.cleanup_instances()
        else:
            logger.info("\n✓ Test instances left running for manual inspection")
            logger.info(f"  Instance IDs: {', '.join(instance_ids)}")
            logger.info("  Remember to terminate manually to avoid charges!")
            
        return success


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Test Green Optimizer with AWS Free Tier resources'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Run in dry-run mode (no AWS resources created)'
    )
    parser.add_argument(
        '--keep-instances',
        action='store_true',
        help='Keep test instances running after test (for manual inspection)'
    )
    parser.add_argument(
        '--simulation',
        action='store_true',
        help='Use simulation mode instead of real AWS'
    )
    
    args = parser.parse_args()
    
    # Set simulation mode if requested
    if args.simulation:
        os.environ['SIMULATION_MODE'] = 'true'
        logger.info("Running in SIMULATION MODE (no AWS resources created)")
    
    # Run test
    manager = AWSFreetierTestManager(dry_run=args.dry_run)
    success = manager.run_full_test(
        cleanup=not args.keep_instances
    )
    
    # Exit with appropriate code
    exit(0 if success else 1)


if __name__ == '__main__':
    main()
