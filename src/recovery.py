import logging
import time
from datetime import datetime, timezone
from health_check import AWSHealthChecker
from failover import RDSFailoverManager
from backup import S3BackupManager

logger = logging.getLogger("dr-recovery")


class DisasterRecoveryOrchestrator:
    """
    Orchestrates full disaster recovery workflow:
    1. Detect failure via health checks
    2. Trigger automated failover
    3. Validate recovery
    4. Generate RTO/RPO benchmark report
    """

    def __init__(self, config: dict):
        self.config = config
        self.primary_region = config["primary_region"]
        self.dr_region = config["dr_region"]
        self.health_checker = AWSHealthChecker(self.primary_region)
        self.failover_manager = RDSFailoverManager(
            self.primary_region, self.dr_region)
        self.backup_manager = S3BackupManager(
            self.primary_region, self.dr_region)
        logger.info("DR Orchestrator initialized")

    def run_dr_test(self) -> dict:
        """
        Execute a full DR test: health check → failover
        → validate → benchmark RTO/RPO.
        """
        test_start = time.time()
        logger.info("=== Starting DR Test ===")
        report = {
            "test_started_at": datetime.now(
                timezone.utc).isoformat(),
            "primary_region": self.primary_region,
            "dr_region": self.dr_region,
            "health_check": None,
            "failover_results": [],
            "replication_validation": None,
            "overall_success": False,
            "total_rto_seconds": None
        }

        # Step 1 — Health Check
        logger.info("Step 1: Running health checks...")
        health = self.health_checker.run_full_check(
            rds_instances=self.config.get("rds_instances", []),
            s3_buckets=self.config.get("s3_buckets", [])
        )
        report["health_check"] = health

        # Step 2 — Failover
        logger.info("Step 2: Executing failover...")
        for db_id in self.config.get("rds_instances", []):
            result = self.failover_manager.trigger_failover(db_id)
            report["failover_results"].append(result)

        # Step 3 — Validate Replication
        logger.info("Step 3: Validating replication...")
        buckets = self.config.get("s3_buckets", [])
        if len(buckets) >= 2:
            validation = self.backup_manager.validate_replication(
                buckets[0], buckets[1])
            report["replication_validation"] = validation

        # Step 4 — Benchmark
        total_rto = time.time() - test_start
        report["total_rto_seconds"] = round(total_rto, 2)
        report["completed_at"] = datetime.now(
            timezone.utc).isoformat()
        successful_failovers = sum(
            1 for r in report["failover_results"]
            if r.get("success", False)
        )
        report["overall_success"] = (
            successful_failovers == len(
                self.config.get("rds_instances", [])))

        logger.info(
            f"=== DR Test Complete === "
            f"RTO={total_rto:.2f}s "
            f"success={report['overall_success']}")
        return report