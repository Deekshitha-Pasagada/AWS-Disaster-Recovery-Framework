import boto3
import logging
import time
from datetime import datetime, timezone
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("dr-backup")


class S3BackupManager:
    """
    Manages S3 cross-region replication and snapshot backups
    for disaster recovery. Implements backup strategies with
    retention policies and recovery validation.
    """

    def __init__(self, source_region: str, target_region: str):
        self.source_region = source_region
        self.target_region = target_region
        self.s3_source = boto3.client("s3", region_name=source_region)
        self.s3_target = boto3.client("s3", region_name=target_region)
        logger.info(
            f"BackupManager: {source_region} → {target_region}")

    def enable_cross_region_replication(
        self,
        source_bucket: str,
        target_bucket: str,
        iam_role_arn: str
    ) -> bool:
        """Enable S3 cross-region replication for DR."""
        try:
            replication_config = {
                "Role": iam_role_arn,
                "Rules": [{
                    "ID": f"dr-replication-{source_bucket}",
                    "Status": "Enabled",
                    "Filter": {"Prefix": ""},
                    "Destination": {
                        "Bucket": f"arn:aws:s3:::{target_bucket}",
                        "ReplicationTime": {
                            "Status": "Enabled",
                            "Time": {"Minutes": 15}
                        },
                        "Metrics": {
                            "Status": "Enabled",
                            "EventThreshold": {"Minutes": 15}
                        }
                    },
                    "DeleteMarkerReplication": {"Status": "Enabled"}
                }]
            }
            self.s3_source.put_bucket_replication(
                Bucket=source_bucket,
                ReplicationConfiguration=replication_config
            )
            logger.info(
                f"Replication enabled: {source_bucket} → {target_bucket}")
            return True
        except Exception as e:
            logger.error(f"Replication setup failed: {e}")
            return False

    def create_snapshot(
        self,
        bucket_name: str,
        snapshot_prefix: str = "snapshots/"
    ) -> Optional[str]:
        """Create a point-in-time snapshot of bucket contents."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        snapshot_key = f"{snapshot_prefix}{timestamp}/manifest.json"
        try:
            paginator = self.s3_source.get_paginator("list_objects_v2")
            objects = []
            for page in paginator.paginate(Bucket=bucket_name):
                for obj in page.get("Contents", []):
                    objects.append({
                        "key": obj["Key"],
                        "size": obj["Size"],
                        "last_modified": obj[
                            "LastModified"].isoformat()
                    })
            import json
            manifest = {
                "snapshot_time": timestamp,
                "bucket": bucket_name,
                "object_count": len(objects),
                "objects": objects
            }
            self.s3_source.put_object(
                Bucket=bucket_name,
                Key=snapshot_key,
                Body=json.dumps(manifest, indent=2),
                ContentType="application/json"
            )
            logger.info(
                f"Snapshot created: {snapshot_key} "
                f"({len(objects)} objects)")
            return snapshot_key
        except Exception as e:
            logger.error(f"Snapshot failed: {e}")
            return None

    def validate_replication(
        self,
        source_bucket: str,
        target_bucket: str
    ) -> dict:
        """Validate replication by comparing object counts."""
        try:
            source_count = self._count_objects(
                self.s3_source, source_bucket)
            target_count = self._count_objects(
                self.s3_target, target_bucket)
            in_sync = source_count == target_count
            result = {
                "source_objects": source_count,
                "target_objects": target_count,
                "in_sync": in_sync,
                "replication_lag": abs(source_count - target_count)
            }
            logger.info(f"Replication validation: {result}")
            return result
        except Exception as e:
            logger.error(f"Validation failed: {e}")
            return {"in_sync": False, "error": str(e)}

    def _count_objects(self, client, bucket: str) -> int:
        try:
            paginator = client.get_paginator("list_objects_v2")
            count = 0
            for page in paginator.paginate(Bucket=bucket):
                count += page.get("KeyCount", 0)
            return count
        except Exception:
            return 0