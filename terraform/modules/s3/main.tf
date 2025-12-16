# ============================================================================
# S3 Module - Object Storage
# ============================================================================

# ----------------------------------------------------------------------------
# Main S3 Bucket
# ----------------------------------------------------------------------------
resource "aws_s3_bucket" "main" {
  bucket        = "${var.project_name}-${var.environment}-${var.aws_account_id}"
  force_destroy = true

  tags = {
    Name = "${var.project_name}-${var.environment}-bucket"
  }
}

# ----------------------------------------------------------------------------
# Bucket Versioning
# ----------------------------------------------------------------------------
resource "aws_s3_bucket_versioning" "main" {
  bucket = aws_s3_bucket.main.id

  versioning_configuration {
    status = "Enabled"
  }
}

# ----------------------------------------------------------------------------
# Server-Side Encryption
# ----------------------------------------------------------------------------
resource "aws_s3_bucket_server_side_encryption_configuration" "main" {
  bucket = aws_s3_bucket.main.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
    bucket_key_enabled = true
  }
}

# ----------------------------------------------------------------------------
# Block Public Access
# ----------------------------------------------------------------------------
resource "aws_s3_bucket_public_access_block" "main" {
  bucket = aws_s3_bucket.main.id

  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

# ----------------------------------------------------------------------------
# Lifecycle Configuration
# ----------------------------------------------------------------------------
resource "aws_s3_bucket_lifecycle_configuration" "main" {
  bucket = aws_s3_bucket.main.id

  rule {
    id     = "delete-old-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days = 90
    }
  }

  rule {
    id     = "transition-old-artifacts"
    status = "Enabled"

    filter {
      prefix = "argo-artifacts/"
    }

    transition {
      days          = 30
      storage_class = "STANDARD_IA"
    }

    transition {
      days          = 90
      storage_class = "GLACIER"
    }
  }

  rule {
    id     = "expire-old-artifacts"
    status = "Enabled"

    filter {
      prefix = "argo-artifacts/"
    }

    expiration {
      days = 180
    }
  }
}

# ----------------------------------------------------------------------------
# CORS Configuration (for frontend uploads)
# ----------------------------------------------------------------------------
resource "aws_s3_bucket_cors_configuration" "main" {
  bucket = aws_s3_bucket.main.id

  cors_rule {
    allowed_headers = ["*"]
    allowed_methods = ["GET", "PUT", "POST", "DELETE", "HEAD"]
    allowed_origins = ["*"]
    expose_headers  = ["ETag"]
    max_age_seconds = 3000
  }
}

# ----------------------------------------------------------------------------
# Bucket Policy for EKS Access
# ----------------------------------------------------------------------------
resource "aws_s3_bucket_policy" "main" {
  bucket = aws_s3_bucket.main.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid       = "AllowSSLRequestsOnly"
        Effect    = "Deny"
        Principal = "*"
        Action    = "s3:*"
        Resource = [
          aws_s3_bucket.main.arn,
          "${aws_s3_bucket.main.arn}/*"
        ]
        Condition = {
          Bool = {
            "aws:SecureTransport" = "false"
          }
        }
      }
    ]
  })
}

# ----------------------------------------------------------------------------
# Create Folder Structure
# ----------------------------------------------------------------------------
resource "aws_s3_object" "banks_folder" {
  bucket       = aws_s3_bucket.main.id
  key          = "banks/"
  content_type = "application/x-directory"
}

resource "aws_s3_object" "mlflow_artifacts_folder" {
  bucket       = aws_s3_bucket.main.id
  key          = "mlflow-artifacts/"
  content_type = "application/x-directory"
}

resource "aws_s3_object" "argo_artifacts_folder" {
  bucket       = aws_s3_bucket.main.id
  key          = "argo-artifacts/"
  content_type = "application/x-directory"
}

# Sample bank folders
resource "aws_s3_object" "sample_bank_folders" {
  for_each = toset([
    "banks/commercial_bank_ceylon/",
    "banks/commercial_bank_ceylon/raw/",
    "banks/commercial_bank_ceylon/processed/",
    "banks/commercial_bank_ceylon/models/",
    "banks/sampath_bank/",
    "banks/sampath_bank/raw/",
    "banks/sampath_bank/processed/",
    "banks/sampath_bank/models/",
    "banks/hnb/",
    "banks/hnb/raw/",
    "banks/hnb/processed/",
    "banks/hnb/models/"
  ])

  bucket       = aws_s3_bucket.main.id
  key          = each.key
  content_type = "application/x-directory"
}

# ----------------------------------------------------------------------------
# IAM Policy for S3 Access
# ----------------------------------------------------------------------------
resource "aws_iam_policy" "s3_access" {
  name        = "${var.project_name}-${var.environment}-s3-access-policy"
  description = "Policy for accessing S3 bucket from EKS"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:ListBucket",
          "s3:GetBucketLocation"
        ]
        Resource = aws_s3_bucket.main.arn
      },
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "s3:DeleteObject",
          "s3:GetObjectVersion"
        ]
        Resource = "${aws_s3_bucket.main.arn}/*"
      }
    ]
  })

  tags = {
    Name = "${var.project_name}-${var.environment}-s3-access-policy"
  }
}