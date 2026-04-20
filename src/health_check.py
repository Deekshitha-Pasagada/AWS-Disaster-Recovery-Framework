import boto3
import logging
from typing import Dict, List
from datetime import datetime, timezone

logger = logging.getLogger("dr-health")


class AWSHealthChecker:
    """
    Monitors health of AWS resources critical for DR —
    RDS instances, S3 buckets, EC2 instances.
    Used to trigger automated failover decisions.
    """

    def __init__(self, region: str):
        self.region = region
        self.rds = boto3.client("rds", region_name=region)
        self.ec2 = boto3.client("ec2", region_name=region)
        self.s3 = boto3.client("s3", region_name=region)
        logger.info(f"HealthChecker initialized: {region}")

    def check_rds(self, db_identifier: str) -> Dict:
        """Check RDS instance health and availability."""
        try:
            response = self.rds.describe_db_instances(
                DBInstanceIdentifier=db_identifier)
            instance = response["DBInstances"][0]
            status = instance["DBInstanceStatus"]
            is_healthy = status == "available"
            result = {
                "resource": db_identifier,
                "type": "RDS",
                "status": status,
                "healthy": is_healthy,
                "engine": instance.get("Engine"),
                "multi_az": instance.get("MultiAZ", False),
                "region": self.region,
                "checked_at": datetime.now(timezone.utc).isoformat()
            }
            logger.info(
                f"RDS {db_identifier}: {status} "
                f"(healthy={is_healthy})")
            return result
        except Exception as e:
            logger.error(f"RDS health check failed: {e}")
            return {
                "resource": db_identifier, "type": "RDS",
                "healthy": False, "error": str(e)
            }

    def check_s3(self, bucket_name: str) -> Dict:
        """Check S3 bucket accessibility."""
        try:
            self.s3.head_bucket(Bucket=bucket_name)
            result = {
                "resource": bucket_name,
                "type": "S3",
                "status": "accessible",
                "healthy": True,
                "region": self.region,
                "checked_at": datetime.now(timezone.utc).isoformat()
            }
            logger.info(f"S3 {bucket_name}: accessible")
            return result
        except Exception as e:
            logger.error(f"S3 health check failed: {e}")
            return {
                "resource": bucket_name, "type": "S3",
                "healthy": False, "error": str(e)
            }

    def run_full_check(
        self,
        rds_instances: List[str],
        s3_buckets: List[str]
    ) -> Dict:
        """Run full health check across all critical resources."""
        results = {
            "region": self.region,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "rds": [],
            "s3": [],
            "overall_healthy": True
        }
        for db_id in rds_instances:
            check = self.check_rds(db_id)
            results["rds"].append(check)
            if not check.get("healthy"):
                results["overall_healthy"] = False

        for bucket in s3_buckets:
            check = self.check_s3(bucket)
            results["s3"].append(check)
            if not check.get("healthy"):
                results["overall_healthy"] = False

        logger.info(
            f"Full health check: "
            f"overall_healthy={results['overall_healthy']}")
        return results