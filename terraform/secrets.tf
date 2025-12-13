
# AWS Secrets Manager

# RDS Master Password
resource "aws_secretsmanager_secret" "rds_password" {
  name                    = "${var.project_name}/${var.environment}/rds/master-password"
  description             = "RDS master password"
  recovery_window_in_days = 7

  tags = {
    Name = "${var.project_name}-${var.environment}-rds-password"
  }
}

resource "aws_secretsmanager_secret_version" "rds_password" {
  secret_id     = aws_secretsmanager_secret.rds_password.id
  secret_string = var.rds_password
}

# RDS Connection String
resource "aws_secretsmanager_secret" "rds_connection" {
  name                    = "${var.project_name}/${var.environment}/rds/connection"
  description             = "RDS connection details"
  recovery_window_in_days = 7

  tags = {
    Name = "${var.project_name}-${var.environment}-rds-connection"
  }
}

resource "aws_secretsmanager_secret_version" "rds_connection" {
  secret_id = aws_secretsmanager_secret.rds_connection.id
  secret_string = jsonencode({
    host     = module.rds.db_instance_address
    port     = module.rds.db_instance_port
    database = var.rds_database_name
    username = var.rds_username
    password = var.rds_password
    jdbc_url = "jdbc:postgresql://${module.rds.db_instance_endpoint}/${var.rds_database_name}"
  })
}

output "rds_secret_arn" {
  description = "ARN of RDS password secret"
  value       = aws_secretsmanager_secret.rds_password.arn
  sensitive   = true
}