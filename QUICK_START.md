#  Quick Start: Run Your Autonomous System (5 Minutes)

## Prerequisites
- AWS Account with credentials configured
- OpenAI API key set
- Python 3.9+ with dependencies installed

---

##  The 5-Minute Fast Track

###  **Set Environment Variables** (30 seconds)
```bash
# Copy and paste your credentials
export AWS_REGION=us-east-1
export AWS_ACCESS_KEY_ID=your_key_here
export AWS_SECRET_ACCESS_KEY=your_secret_here
export OPENAI_API_KEY=your_openai_key_here
export SAFE_MODE=true
export AUTO_EXECUTE_LOW_RISK=true
```

###  **Create Test Infrastructure** (2 minutes)
```bash
python test_aws_freetier.py

# Expected output:
# ✓ AWS Client initialized
# ✓ Created 2 instances (t3.micro)
# ✓ UserData script will generate CPU load automatically
# ✓ CloudWatch metrics will appear in 5-10 minutes
```

** IMPORTANT**: Wait 10 minutes before step 3!

During wait time:
- UserData script installs stress tool on instances
- Stress tool generates 4-CPU load
- CloudWatch collects metrics (5-10 min delay)

###  **Run One Optimization Cycle** (2 minutes)
```bash
python -m src.main --once

# Watch the output:
# [1]   OBSERVER - Found 2 instances
# [2]  THINKER - Generated insights
# [3]  ACTOR - Executed actions
# [4]  VERIFIER - All passed
# [5]  LEARNER - Knowledge stored
```

###  **Check Results**
```bash
# See what changed
aws ec2 describe-instances --query 'Reservations[].Instances[].{ID:InstanceId,Type:InstanceType}' --output table

# Verify actions were taken
grep "EXECUTED successfully" *.log

# Calculate savings
grep "Estimated Savings" *.log
```

---

##  Expected Results

### After First Cycle (if metrics available):

**Scenario A: High CPU (from stress tool)**
```
Observer: CPU = 85% (stress tool running)
Thinker: "CPU > 70% → scale up"
Actor:  Instance changed to larger type
Result:  System optimized
```

**Scenario B: No metrics yet**
```
Observer: No metrics available
Thinker: "Waiting for metrics (< 10 min old)"
Actor:  SKIPPED (wait_for_metrics)
Result: Rerun in 5 minutes
```

---

##  Run Continuously (If You Want)

After successful test:

```bash
# Run continuous optimization (5-minute cycles)
python -m src.main

# Monitor in real-time
tail -f stdout.log | grep "EXECUTED\|ACTOR\|Action"

# In another terminal, watch instances change
watch -n 5 'aws ec2 describe-instances --region us-east-1 --query "Reservations[].Instances[].[InstanceId,InstanceType,State.Name]" --output table'
```

---

##  Validation Checklist

- [ ] Instances created with test script
- [ ] CloudWatch shows CPU metrics rising
- [ ] First cycle runs without errors
- [ ] Actions executed (or waiting for metrics)
- [ ] Logs show decision reasoning
- [ ] cost savings calculated

---

##  Cleanup When Done

```bash
# Delete test instances
aws ec2 terminate-instances --instance-ids $(
  aws ec2 describe-instances \
    --filters "Name=tag:ManagedBy,Values=test_aws_freetier.py" \
    --query 'Reservations[].Instances[].InstanceId' \
    --output text
)

# Verify cleanup
aws ec2 describe-instances --query 'Reservations[].Instances[].[InstanceId,State.Name]' --output table
```

---

##  Troubleshooting

| Problem | Solution |
|---------|----------|
| "No metrics available" | Wait 10+ minutes after instance creation |
| "0% CPU" | Metrics delayed, wait another 5 minutes |
| "Connection refused" | Check AWS credentials in environment |
| "Empty knowledge base" | Normal - fills up after multiple cycles |
| "No instances found" | Run `test_aws_freetier.py` first |

---

##  Full Documentation

For more details, see:
- `AUTONOMOUS_OPERATION.md` - Complete operational guide
- `UPGRADE_SUMMARY.md` - What's been improved
- `README.md` - Project overview

---

##  For Your Viva

**Prepare This Demo:**

1. Create instances (show command)
2. Wait 5 minutes (explain workload generation)
3. Run optimizer (show output)
4. Show before/after instance type
5. Explain safety guards (show logs)
6. Show cost savings calculation

**Key Points:**
-  Real AWS integration (not simulation)
-  Real metrics (24-hour CloudWatch data)
-  Autonomous execution (no human approval)
-  Intelligent decisions (threshold + AI)
-  Continuous learning (knowledge base grows)

---

You're ready!  Run `python test_aws_freetier.py` right now!
