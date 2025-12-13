# ============================================================================
# General Configuration Variables
# ============================================================================
variable "aws_region" {
  description = "AWS region for resources"
  type        = string
  default     = "ap-southeast-1"
}

variable "project_name" {
  description = "Project name for resource naming"
  type        = string
}

variable "environment" {
  description = "Environment name (dev, staging, prod)"
  type        = string
}

variable "owner" {
  description = "Owner of the resources"
  type        = string
}

# ============================================================================
# VPC Configuration Variables
# ============================================================================
variable "vpc_cidr" {
  description = "CIDR block for VPC"
  type        = string
  default     = "10.0.0.0/16"
}

variable "availability_zones" {
  description = "List of availability zones"
  type        = list(string)
  default     = []
}

variable "public_subnet_cidrs" {
  description = "CIDR blocks for public subnets"
  type        = list(string)
}

variable "private_subnet_cidrs" {
  description = "CIDR blocks for private subnets"
  type        = list(string)
}

variable "enable_nat_gateway" {
  description = "Enable NAT Gateway for private subnets"
  type        = bool
  default     = true
}

variable "single_nat_gateway" {
  description = "Use a single NAT Gateway for all AZs (cost optimization)"
  type        = bool
  default     = true
}

# ============================================================================
# EKS Configuration Variables
# ============================================================================
variable "cluster_name" {
  description = "Name of the EKS cluster"
  type        = string
}

variable "eks_cluster_version" {
  description = "Kubernetes version for EKS cluster"
  type        = string
  default     = "1.31"
}

variable "node_group_name" {
  description = "Name of the EKS node group"
  type        = string
  default     = "general-purpose"
}

variable "eks_node_instance_types" {
  description = "EC2 instance types for EKS nodes"
  type        = list(string)
  default     = ["t3.medium"]

  validation {
    condition     = length(var.eks_node_instance_types) > 0
    error_message = "At least one instance type must be specified."
  }
}

variable "eks_node_capacity_type" {
  description = "Capacity type for EKS nodes (ON_DEMAND or SPOT)"
  type        = string
  default     = "SPOT"
}

variable "eks_node_desired_size" {
  description = "Desired number of EKS nodes"
  type        = number
  default     = 2
}

variable "eks_node_min_size" {
  description = "Minimum number of EKS nodes"
  type        = number
  default     = 1
}

variable "eks_node_max_size" {
  description = "Maximum number of EKS nodes"
  type        = number
  default     = 4

  validation {
    condition     = var.eks_node_max_size >= var.eks_node_min_size
    error_message = "max_size must be >= min_size."
  }
}

variable "eks_node_disk_size" {
  description = "Disk size in GB for EKS nodes"
  type        = number
  default     = 30
}

# ============================================================================
# RDS Configuration Variables
# ============================================================================
variable "rds_instance_class" {
  description = "RDS instance class"
  type        = string
  default     = "db.t3.micro"
}

variable "rds_allocated_storage" {
  description = "Allocated storage in GB for RDS"
  type        = number
  default     = 20
}

variable "rds_engine_version" {
  description = "PostgreSQL engine version"
  type        = string
  default     = "15.5"
}

variable "rds_database_name" {
  description = "Name of the application database"
  type        = string
  default     = "application"
}

variable "rds_username" {
  description = "Master username for RDS"
  type        = string
  default     = "admin"
}

variable "rds_password" {
  description = "RDS master password"
  type        = string
  sensitive   = true

  validation {
    condition     = length(var.rds_password) >= 16
    error_message = "Password must be at least 16 characters long."
  }

  validation {
    condition     = can(regex("[A-Z]", var.rds_password))
    error_message = "Password must contain at least one uppercase letter."
  }

  validation {
    condition     = can(regex("[a-z]", var.rds_password))
    error_message = "Password must contain at least one lowercase letter."
  }

  validation {
    condition     = can(regex("[0-9]", var.rds_password))
    error_message = "Password must contain at least one number."
  }

  validation {
    condition     = can(regex("[!@#$%^&*()_+]", var.rds_password))
    error_message = "Password must contain at least one special character."
  }
}

variable "mlflow_database_name" {
  description = "Name of the MLflow database"
  type        = string
  default     = "mlflow"
}

# ============================================================================
# ECR Configuration Variables
# ============================================================================
variable "ecr_repository_names" {
  description = "List of ECR repository names to create"
  type        = list(string)
  default     = []
}

# ============================================================================
# Cost Optimization Variables
# ============================================================================
variable "enable_cost_optimization" {
  description = "Enable cost optimization features"
  type        = bool
  default     = true
}

variable "auto_shutdown_enabled" {
  description = "Enable automatic shutdown during non-business hours"
  type        = bool
  default     = false
}

# ============================================================================
# Budget and Monitoring Variables
# ============================================================================
variable "budget_alert_email" {
  description = "Email address for budget alerts"
  type        = string
  default     = "dilrangachanuka843@gmail.com"
}

variable "alert_email" {
  description = "Email for CloudWatch alarms"
  type        = string
  default     = "dilrangachanuka843@gmail.com"
}

# ============================================================================
# Tags
# ============================================================================
variable "tags" {
  description = "Common tags to apply to all resources"
  type        = map(string)
  default     = {}
}