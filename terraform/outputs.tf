# ============================================================================
# VPC Outputs
# ============================================================================
output "vpc_id" {
  description = "ID of the VPC"
  value       = module.vpc.vpc_id
}

output "vpc_cidr" {
  description = "CIDR block of the VPC"
  value       = module.vpc.vpc_cidr
}

output "public_subnet_ids" {
  description = "IDs of public subnets"
  value       = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  description = "IDs of private subnets"
  value       = module.vpc.private_subnet_ids
}

output "nat_gateway_ip" {
  description = "Elastic IP of NAT Gateway"
  value       = module.vpc.nat_gateway_ip
}

# ============================================================================
# EKS Outputs
# ============================================================================
output "cluster_name" {
  description = "Name of the EKS cluster"
  value       = module.eks.cluster_name
}

output "cluster_endpoint" {
  description = "Endpoint for EKS cluster API server"
  value       = module.eks.cluster_endpoint
}

output "cluster_version" {
  description = "Kubernetes version of the cluster"
  value       = module.eks.cluster_version
}

output "cluster_security_group_id" {
  description = "Security group ID of the EKS cluster"
  value       = module.eks.cluster_security_group_id
}

output "node_group_status" {
  description = "Status of the EKS node group"
  value       = module.eks.node_group_status
}

output "kubectl_config_command" {
  description = "Command to configure kubectl"
  value       = "aws eks update-kubeconfig --name ${module.eks.cluster_name} --region ${var.aws_region}"
}

# ============================================================================
# RDS Outputs
# ============================================================================
output "rds_endpoint" {
  description = "Connection endpoint for RDS instance"
  value       = module.rds.db_instance_endpoint
}

output "rds_address" {
  description = "Hostname of the RDS instance"
  value       = module.rds.db_instance_address
}

output "rds_port" {
  description = "Port of the RDS instance"
  value       = module.rds.db_instance_port
}

output "database_name" {
  description = "Name of the application database"
  value       = var.rds_database_name
}

output "mlflow_database_name" {
  description = "Name of the MLflow database"
  value       = var.mlflow_database_name
}

output "db_connection_string" {
  description = "JDBC connection string for application database"
  value       = "jdbc:postgresql://${module.rds.db_instance_endpoint}/${var.rds_database_name}"
  sensitive   = false
}

output "mlflow_connection_string" {
  description = "Connection string for MLflow database"
  value       = "postgresql://${var.rds_username}:PASSWORD@${module.rds.db_instance_address}:${module.rds.db_instance_port}/${var.mlflow_database_name}"
  sensitive   = false
}

# ============================================================================
# S3 Outputs
# ============================================================================
output "s3_bucket_name" {
  description = "Name of the main S3 bucket"
  value       = module.s3.bucket_name
}

output "s3_bucket_arn" {
  description = "ARN of the main S3 bucket"
  value       = module.s3.bucket_arn
}

output "s3_bucket_region" {
  description = "Region of the S3 bucket"
  value       = module.s3.bucket_region
}

# ============================================================================
# ECR Outputs
# ============================================================================
output "ecr_repository_urls" {
  description = "URLs of ECR repositories"
  value       = module.ecr.repository_urls
}

output "ecr_login_command" {
  description = "AWS CLI command to login to ECR"
  value       = "aws ecr get-login-password --region ${var.aws_region} | docker login --username AWS --password-stdin ${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com"
}

# ============================================================================
# Summary Output
# ============================================================================
output "infrastructure_summary" {
  description = "Summary of deployed infrastructure"
  value = {
    vpc = {
      id   = module.vpc.vpc_id
      cidr = module.vpc.vpc_cidr
    }
    eks = {
      cluster_name = module.eks.cluster_name
      version      = module.eks.cluster_version
      endpoint     = module.eks.cluster_endpoint
    }
    rds = {
      endpoint  = module.rds.db_instance_endpoint
      databases = [var.rds_database_name, var.mlflow_database_name]
    }
    s3 = {
      bucket_name = module.s3.bucket_name
    }
    ecr = {
      repositories = var.ecr_repository_names
    }
  }
}

# ============================================================================
# Next Steps
# ============================================================================
output "next_steps" {
  description = "Commands to run after infrastructure is ready"
  value       = <<-EOT
    ╔════════════════════════════════════════════════════════════════╗
    ║           Infrastructure Deployment Completed!                 ║
    ╚════════════════════════════════════════════════════════════════╝
    
    📋 NEXT STEPS:
    
    1. Configure kubectl:
       ${format("%-60s", "aws eks update-kubeconfig --name ${module.eks.cluster_name} --region ${var.aws_region}")}
    
    2. Verify cluster access:
       kubectl get nodes
    
    3. Check node status:
       kubectl get nodes -o wide
    
    4. Login to ECR:
       ${format("%-60s", "aws ecr get-login-password --region ${var.aws_region} | docker login --username AWS --password-stdin ${data.aws_caller_identity.current.account_id}.dkr.ecr.${var.aws_region}.amazonaws.com")}
    
    5. Test RDS connection:
       psql -h ${module.rds.db_instance_address} -U ${var.rds_username} -d ${var.rds_database_name}
    
    6. Verify S3 bucket:
       aws s3 ls s3://${module.s3.bucket_name}/
    
    ✅ All resources are ready for Day 2 (MLOps Platform Setup)!
  EOT
}

# ============================================================================
# Cost Tracking
# ============================================================================
output "estimated_monthly_cost" {
  description = "Estimated monthly cost breakdown (USD)"
  value = {
    eks_control_plane = "$73.00"
    ec2_nodes         = "$30.00 (2x t3.medium SPOT)"
    nat_gateway       = "$32.00"
    rds               = "$0.00 (free tier eligible)"
    s3                = "$1-5 (depending on usage)"
    ecr               = "$1-3 (depending on storage)"
    total_estimate    = "~$135-145/month"
    note              = "Costs may vary based on usage and region"
  }
}