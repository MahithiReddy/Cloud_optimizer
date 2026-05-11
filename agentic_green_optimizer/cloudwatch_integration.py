import boto3
import json
import logging
from datetime import datetime
from typing import Dict, Any, List
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

AWS_REGION = os.getenv('AWS_REGION', 'us-east-1')


class CloudWatchResults:

    def __init__(self):
        self.logs_client = boto3.client('logs', region_name=AWS_REGION)
        self.cloudwatch_client = boto3.client('cloudwatch', region_name=AWS_REGION)
        self.ec2_client = boto3.client('ec2', region_name=AWS_REGION)

        self.log_group = '/aws/green-optimizer'
        self.log_stream = f"optimization-results-{datetime.utcnow().strftime('%Y-%m-%d')}"
        self.sequence_token = None

        self._ensure_log_group()

    def _ensure_log_group(self):
        try:
            self.logs_client.create_log_group(logGroupName=self.log_group)
        except:
            pass

        try:
            self.logs_client.create_log_stream(
                logGroupName=self.log_group,
                logStreamName=self.log_stream
            )
        except:
            pass

    #  SAFE LENGTH FUNCTION
    def _safe_len(self, value):
        if isinstance(value, (list, dict)):
            return len(value)
        if isinstance(value, int):
            return value
        return 0
    
    def _safe_int(self, value, default=0):
        """Safely convert value to int."""
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            return int(value)
        if isinstance(value, list):
            return len(value)
        return default
    
    def _calculate_metrics_from_results(self, results: Dict[str, Any]) -> Dict[str, Any]:
        """Extract and calculate key metrics from results."""
        stages = results.get('stages', {})
        observation = stages.get('observation', {})
        thinking = stages.get('thinking', {})
        acting = stages.get('acting', {})
        learning = stages.get('learning', {})
        
        #  DEBUG: Log what we're extracting
        logger.info("\n" + "="*60)
        logger.info(" CLOUDWATCH METRIC EXTRACTION DEBUG")
        logger.info("="*60)
        logger.info(f"Observation stage keys: {observation.keys()}")
        logger.info(f"Thinking stage keys: {thinking.keys()}")
        logger.info(f"Acting stage keys: {acting.keys()}")
        logger.info(f"Learning stage keys: {learning.keys()}")
        
        # Extract instances analyzed (from observation stage)
        # Try multiple possible keys for flexibility
        instances_available = observation.get('metrics_available', {})
        instances_analyzed = self._safe_int(
            observation.get('instances_monitored') or len(instances_available),
            default=len(instances_available) if isinstance(instances_available, dict) else 0
        )
        
        # Extract insights generated (from thinking stage)
        insights_generated = self._safe_int(
            thinking.get('insights_generated') or len(thinking.get('insights', [])),
            default=len(thinking.get('insights', []))
        )
        
        # Extract actions executed (already an int from orchestrator)
        actions_executed = self._safe_int(acting.get('actions_executed', 0))
        actions_skipped = self._safe_int(acting.get('actions_skipped', 0))
        actions_failed = self._safe_int(acting.get('actions_failed', 0))
        
        # Extract learning entries (already an int from learner)
        learning_entries = self._safe_int(learning.get('knowledge_entries', 0))
        
        # Get execution details to count specific action types
        execution_details = acting.get('execution_details', [])
        stop_count = sum(1 for d in execution_details if isinstance(d, dict) and d.get('type') == 'stop_instance' and d.get('success'))
        start_count = sum(1 for d in execution_details if isinstance(d, dict) and d.get('type') == 'start_instance' and d.get('success'))
        downsize_count = sum(1 for d in execution_details if isinstance(d, dict) and d.get('type') == 'downsize_instance' and d.get('success'))
        scale_up_count = sum(1 for d in execution_details if isinstance(d, dict) and d.get('type') == 'scale_up' and d.get('success'))
        
        # Calculate savings (estimated from insights)
        insights = thinking.get('insights', [])
        total_savings = sum(float(i.get('expected_savings', 0)) for i in insights if isinstance(i, dict))
        
        # Estimate monthly and annual savings
        monthly_savings = total_savings * 30
        annual_savings = total_savings * 365
        
        # 🔍 DEBUG: Log extracted values BEFORE sending to CloudWatch
        logger.info("\n EXTRACTED METRICS:")
        logger.info(f"  InstancesAnalyzed: {instances_analyzed} (type: {type(instances_analyzed).__name__})")
        logger.info(f"  InsightsGenerated: {insights_generated} (type: {type(insights_generated).__name__})")
        logger.info(f"  ActionsExecuted: {actions_executed} (type: {type(actions_executed).__name__})")
        logger.info(f"  ActionsSkipped: {actions_skipped}")
        logger.info(f"  ActionsFailed: {actions_failed}")
        logger.info(f"  LearningEntries: {learning_entries} (type: {type(learning_entries).__name__})")
        logger.info(f"  StopsExecuted: {stop_count}")
        logger.info(f"  StartsExecuted: {start_count}")
        logger.info(f"  DownsizesExecuted: {downsize_count}")
        logger.info(f"  ScaleUpsExecuted: {scale_up_count}")
        logger.info(f"  TotalSavings: ${total_savings:.2f}")
        logger.info(f"  MonthlySavings: ${monthly_savings:.2f}")
        logger.info(f"  AnnualSavings: ${annual_savings:.2f}")
        logger.info("="*60 + "\n")
        
        return {
            "instances_analyzed": instances_analyzed,
            "insights_generated": insights_generated,
            "actions_executed": actions_executed,
            "actions_skipped": actions_skipped,
            "actions_failed": actions_failed,
            "learning_entries": learning_entries,
            "stops_executed": stop_count,
            "starts_executed": start_count,
            "downsizes_executed": downsize_count,
            "scale_ups_executed": scale_up_count,
            "total_savings": total_savings,
            "monthly_savings": monthly_savings,
            "annual_savings": annual_savings,
            "stop_start_ratio": stop_count / max(start_count, 1) if start_count > 0 else 0
        }

    def send_optimization_results(self, results: Dict[str, Any]) -> bool:
        try:
            timestamp_ms = int(datetime.utcnow().timestamp() * 1000)

            #  Extract all metrics with comprehensive debug logging
            logger.info("\n" + "="*60)
            logger.info(" SENDING TO CLOUDWATCH")
            logger.info("="*60)
            logger.info(f"Cycle: {results.get('cycle', 1)}")
            logger.info(f"Timestamp: {results.get('timestamp', 'N/A')}")
            
            summary = self._calculate_metrics_from_results(results)

            message = {
                "timestamp": datetime.utcnow().isoformat(),
                "cycle": results.get("cycle", 1),
                "summary": summary,
                "details": results
            }

            #  HANDLE SEQUENCE TOKEN
            log_event = {
                'logGroupName': self.log_group,
                'logStreamName': self.log_stream,
                'logEvents': [
                    {
                        'timestamp': timestamp_ms,
                        'message': json.dumps(message, default=str)
                    }
                ]
            }

            if self.sequence_token:
                log_event['sequenceToken'] = self.sequence_token

            response = self.logs_client.put_log_events(**log_event)

            self.sequence_token = response.get('nextSequenceToken')

            logger.info(" Sent logs to CloudWatch")

            #  SEND METRICS SAFELY
            self._send_custom_metrics(summary)
            
            logger.info("="*60 + "\n")

            return True

        except Exception as e:
            logger.error(f" CloudWatch Error: {e}")
            return False

    def _send_custom_metrics(self, summary: Dict[str, Any]):
        try:
            #  DEBUG: Log before sending
            logger.info("\n CLOUDWATCH METRICS TO SEND:")
            instances_analyzed = float(summary.get('instances_analyzed', 0))
            insights_generated = float(summary.get('insights_generated', 0))
            actions_executed = float(summary.get('actions_executed', 0))
            learning_entries = float(summary.get('learning_entries', 0))
            stops_executed = float(summary.get('stops_executed', 0))
            starts_executed = float(summary.get('starts_executed', 0))
            downsizes_executed = float(summary.get('downsizes_executed', 0))
            scale_ups_executed = float(summary.get('scale_ups_executed', 0))
            total_savings = float(summary.get('total_savings', 0))
            monthly_savings = float(summary.get('monthly_savings', 0))
            annual_savings = float(summary.get('annual_savings', 0))
            stop_start_ratio = float(summary.get('stop_start_ratio', 0))
            
            logger.info(f"  ✓ InstancesAnalyzed: {instances_analyzed}")
            logger.info(f"  ✓ InsightsGenerated: {insights_generated}")
            logger.info(f"  ✓ ActionsExecuted: {actions_executed}")
            logger.info(f"  ✓ LearningEntries: {learning_entries}")
            logger.info(f"  ✓ StopsExecuted: {stops_executed}")
            logger.info(f"  ✓ StartsExecuted: {starts_executed}")
            logger.info(f"  ✓ DownsizesExecuted: {downsizes_executed}")
            logger.info(f"  ✓ ScaleUpsExecuted: {scale_ups_executed}")
            logger.info(f"  ✓ TotalSavings: ${total_savings:.2f}")
            logger.info(f"  ✓ MonthlySavings: ${monthly_savings:.2f}")
            logger.info(f"  ✓ AnnualSavings: ${annual_savings:.2f}")
            logger.info(f"  ✓ StopStartRatio: {stop_start_ratio:.2f}")
            
            metric_data = [
                {
                    'MetricName': 'InstancesAnalyzed',
                    'Value': instances_analyzed,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'InsightsGenerated',
                    'Value': insights_generated,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'ActionsExecuted',
                    'Value': actions_executed,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'LearningEntries',
                    'Value': learning_entries,
                    'Unit': 'Count'
                },
                #  NEW METRICS
                {
                    'MetricName': 'StopsExecuted',
                    'Value': stops_executed,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'StartsExecuted',
                    'Value': starts_executed,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'DownsizesExecuted',
                    'Value': downsizes_executed,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'ScaleUpsExecuted',
                    'Value': scale_ups_executed,
                    'Unit': 'Count'
                },
                {
                    'MetricName': 'EstimatedSavings',
                    'Value': total_savings,
                    'Unit': 'None'  # Percentage or proportion
                },
                {
                    'MetricName': 'MonthlySavings',
                    'Value': monthly_savings,
                    'Unit': 'None'
                },
                {
                    'MetricName': 'AnnualSavings',
                    'Value': annual_savings,
                    'Unit': 'None'
                },
                {
                    'MetricName': 'StopStartRatio',
                    'Value': stop_start_ratio,
                    'Unit': 'None'
                }
            ]
            
            self.cloudwatch_client.put_metric_data(
                Namespace='GreenOptimizer',
                MetricData=metric_data
            )

            logger.info("✓ Metrics sent to CloudWatch (12 metrics)\n")

        except Exception as e:
            logger.error(f" Metrics error: {e}", exc_info=True)

    def send_infrastructure_snapshot(self):
        try:
            response = self.ec2_client.describe_instances(
                Filters=[{'Name': 'instance-state-name', 'Values': ['running', 'stopped']}]
            )

            total = sum(len(r['Instances']) for r in response['Reservations'])

            self.cloudwatch_client.put_metric_data(
                Namespace='GreenOptimizer',
                MetricData=[
                    {
                        'MetricName': 'TotalInstances',
                        'Value': float(total),
                        'Unit': 'Count'
                    }
                ]
            )

            logger.info(f"✓ Infrastructure snapshot sent: {total}")

        except Exception as e:
            logger.warning(f"Snapshot error: {e}")
    
    def print_cloudwatch_instructions(self):
        """Print instructions on how to view results in CloudWatch"""
        logger.info("""
╔════════════════════════════════════════════════════════════════════════════╗
║                   VIEW RESULTS IN AWS CLOUDWATCH                           ║
╚════════════════════════════════════════════════════════════════════════════╝

OPTION 1: CloudWatch Logs
┌─ Location ────────────────────────────────────────────────────────────────┐
│ https://console.aws.amazon.com/logs/                                     │
├─ Navigation ──────────────────────────────────────────────────────────────┤
│ 1. Click: Log Groups                                                      │
│ 2. Search: /aws/green-optimizer                                           │
│ 3. Click log group                                                        │
│ 4. View logs (one entry per optimization cycle)                          │
└───────────────────────────────────────────────────────────────────────────┘

OPTION 2: CloudWatch Metrics
┌─ Location ────────────────────────────────────────────────────────────────┐
│ https://console.aws.amazon.com/cloudwatch/                               │
├─ Navigation ──────────────────────────────────────────────────────────────┤
│ 1. Click: Metrics                                                         │
│ 2. Select Namespace: GreenOptimizer                                       │
│ 3. View metrics:                                                          │
│    - InstancesAnalyzed                                                    │
│    - InsightsGenerated                                                    │
│    - ActionsExecuted                                                      │
│    - LearningEntries                                                      │
│    - MonthlySavings                                                       │
│    - AnnualSavings                                                        │
│    - TotalInstances                                                       │
└───────────────────────────────────────────────────────────────────────────┘

OPTION 3: Create CloudWatch Dashboard
┌─ Commands ────────────────────────────────────────────────────────────────┐
│ aws cloudwatch put-dashboard \\                                            │
│   --dashboard-name GreenOptimizer \\                                      │
│   --dashboard-body file://dashboard-config.json                          │
└───────────────────────────────────────────────────────────────────────────┘

OPTION 4: AWS CLI
┌─ View Recent Logs ────────────────────────────────────────────────────────┐
│ aws logs tail /aws/green-optimizer --follow                              │
├─ Get Metrics ─────────────────────────────────────────────────────────────┤
│ aws cloudwatch get-metric-statistics \\                                   │
│   --namespace GreenOptimizer \\                                           │
│   --metric-name InstancesAnalyzed \\                                      │
│   --start-time 2026-04-25T00:00:00Z \\                                    │
│   --end-time 2026-04-26T00:00:00Z \\                                      │
│   --period 3600 \\                                                        │
│   --statistics Sum                                                        │
└───────────────────────────────────────────────────────────────────────────┘

 All results are automatically sent to CloudWatch after each optimization cycle.
✓ No additional visualizations needed - use native AWS tools.
        """)
