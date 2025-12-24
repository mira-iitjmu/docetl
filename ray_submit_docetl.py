#!/usr/bin/env python3
"""
DocETL Ray Job Submission
=========================

Submits DocETL pipeline with local Gemma LLM as a Ray Job to run on the cluster.

Prerequisites:
    1. RayCluster must be running:
       kubectl get raycluster -n ds-dev

Usage:
    python ray_submit_docetl.py

    # With custom dashboard address:
    RAY_DASHBOARD_ADDRESS=http://raycluster-nemo-v2-head-svc.ds-dev.svc.cluster.local:8265 python ray_submit_docetl.py
"""

import os
import sys
import time

# Ray Job submission address (dashboard port)
RAY_DASHBOARD_ADDRESS = os.environ.get(
    "RAY_DASHBOARD_ADDRESS",
    "http://raycluster-nemo-v2-head-svc.ds-dev.svc.cluster.local:8265"
)

# Path to the docetl script
SIMPLE_SCRIPT = "/home/datauser/docetl/standalone_pipeline.py"


def submit_ray_job():
    """Submit the DocETL pipeline as a Ray Job."""
    print("=" * 60)
    print("  DocETL Ray Job Submission")
    print("=" * 60)
    print()

    try:
        import ray
        # Set version ignore before importing JobSubmissionClient
        os.environ["RAY_IGNORE_VERSION_MISMATCH"] = "1"
        from ray.job_submission import JobSubmissionClient
    except ImportError:
        print("ERROR: Ray job submission client not available")
        print("  Install with: pip install 'ray[default]'")
        return False

    # Check script exists
    if not os.path.exists(SIMPLE_SCRIPT):
        print(f"ERROR: Simple script not found: {SIMPLE_SCRIPT}")
        return False

    print("1. Connecting to Ray Dashboard...")
    print(f"   Address: {RAY_DASHBOARD_ADDRESS}")

    try:
        client = JobSubmissionClient(RAY_DASHBOARD_ADDRESS)
        print("   Connected successfully")
    except Exception as e:
        print(f"   Failed to connect: {e}")
        print()
        print("   If using port-forward, run in a separate terminal:")
        print("   kubectl port-forward svc/raycluster-nemo-head-svc 8265:8265 -n ds-dev")
        print()
        print("   Then set: RAY_DASHBOARD_ADDRESS=http://localhost:8265")
        return False
    print()

    print("2. Submitting DocETL job...")
    print(f"   Script: {SIMPLE_SCRIPT}")

    # Submit the job with simple script
    job_id = client.submit_job(
        entrypoint="python run_pipeline.py",
        runtime_env={
            "working_dir": "/home/datauser/docetl",
            "env_vars": {
                "RAY_IGNORE_VERSION_MISMATCH": "1",
                "GEMINI_API_KEY": "AIzaSyDZZBqOSTOBeq8zTy2_BcPA6TENWSqMiXA"
            }
        }
    )

    print(f"   Job submitted: {job_id}")
    print()

    print("3. Waiting for job completion...")
    print("   (Press Ctrl+C to stop waiting - job will continue running)")
    print()

    try:
        # Wait and monitor job
        last_status = None
        while True:
            status = client.get_job_status(job_id)
            if status != last_status:
                print(f"   Status: {status}")
                last_status = status

            if str(status) in ["SUCCEEDED", "FAILED", "STOPPED"]:
                break

            time.sleep(5)  # Check every 5 seconds

        print()
        print("4. Job Output:")
        print("-" * 60)
        logs = client.get_job_logs(job_id)
        print(logs)
        print("-" * 60)

        if str(status) == "SUCCEEDED":
            print()
            print("Job completed successfully!")
            return True
        else:
            print()
            print(f"Job ended with status: {status}")
            return False

    except KeyboardInterrupt:
        print()
        print(f"   Stopped waiting. Job {job_id} is still running.")
        print()
        print(f"   Check status with:")
        print(f"   ray job status {job_id} --address {RAY_DASHBOARD_ADDRESS}")
        print()
        print(f"   Get logs with:")
        print(f"   ray job logs {job_id} --address {RAY_DASHBOARD_ADDRESS}")
        return True


def main():
    submit_ray_job()


if __name__ == "__main__":
    main()
