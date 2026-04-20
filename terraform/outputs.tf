output "primary_bucket" {
  description = "Primary S3 bucket name"
  value       = aws_s3_bucket.primary.bucket
}

output "dr_bucket" {
  description = "DR replica S3 bucket name"
  value       = aws_s3_bucket.dr_replica.bucket
}

output "primary_rds_endpoint" {
  description = "Primary RDS endpoint"
  value       = aws_db_instance.primary.endpoint
}

output "dr_replica_endpoint" {
  description = "DR replica RDS endpoint"
  value       = aws_db_instance.dr_replica.endpoint
}

output "rto_target" {
  description = "Recovery Time Objective target"
  value       = "300 seconds"
}

output "rpo_target" {
  description = "Recovery Point Objective target"
  value       = "15 minutes"
}