terraform {
  required_version = ">= 1.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  alias  = "primary"
  region = var.primary_region
}

provider "aws" {
  alias  = "dr"
  region = var.dr_region
}

# Primary S3 Bucket
resource "aws_s3_bucket" "primary" {
  provider = aws.primary
  bucket   = "${var.project_name}-primary-${var.primary_region}"
  tags = {
    Name        = "${var.project_name}-primary"
    Environment = var.environment
    Role        = "primary"
    ManagedBy   = "terraform"
  }
}

# DR Replica S3 Bucket
resource "aws_s3_bucket" "dr_replica" {
  provider = aws.dr
  bucket   = "${var.project_name}-replica-${var.dr_region}"
  tags = {
    Name        = "${var.project_name}-replica"
    Environment = var.environment
    Role        = "dr-replica"
    ManagedBy   = "terraform"
  }
}

# Enable versioning on primary bucket
resource "aws_s3_bucket_versioning" "primary" {
  provider = aws.primary
  bucket   = aws_s3_bucket.primary.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Enable versioning on DR bucket
resource "aws_s3_bucket_versioning" "dr_replica" {
  provider = aws.dr
  bucket   = aws_s3_bucket.dr_replica.id
  versioning_configuration {
    status = "Enabled"
  }
}

# Primary RDS Instance
resource "aws_db_instance" "primary" {
  provider               = aws.primary
  identifier             = "${var.project_name}-primary"
  engine                 = "postgres"
  engine_version         = "15.4"
  instance_class         = var.db_instance_class
  allocated_storage      = var.db_storage_gb
  db_name                = var.db_name
  username               = var.db_username
  password               = var.db_password
  multi_az               = true
  backup_retention_period = 7
  backup_window          = "03:00-04:00"
  skip_final_snapshot    = true
  tags = {
    Name      = "${var.project_name}-primary-db"
    Role      = "primary"
    ManagedBy = "terraform"
  }
}

# DR Read Replica
resource "aws_db_instance" "dr_replica" {
  provider            = aws.dr
  identifier          = "${var.project_name}-dr-replica"
  replicate_source_db = aws_db_instance.primary.arn
  instance_class      = var.db_instance_class
  skip_final_snapshot = true
  tags = {
    Name      = "${var.project_name}-dr-replica"
    Role      = "dr-replica"
    ManagedBy = "terraform"
  }
}

# IAM Role for S3 Replication
resource "aws_iam_role" "replication" {
  provider = aws.primary
  name     = "${var.project_name}-s3-replication-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "s3.amazonaws.com" }
    }]
  })
}