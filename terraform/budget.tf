# ============================================================================
# AWS Budget and Cost Alarms
# ============================================================================

resource "aws_budgets_budget" "monthly_budget" {
  name              = "${var.project_name}-${var.environment}-monthly-budget"
  budget_type       = "COST"
  limit_amount      = "200" # Your budget constraint
  limit_unit        = "USD"
  time_unit         = "MONTHLY"
  time_period_start = "2024-12-01_00:00"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80 # Alert at 80%
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.budget_alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 90 # Alert at 90%
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.budget_alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100 # Alert at 100%
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = [var.budget_alert_email]
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 100 # Forecast alert
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.budget_alert_email]
  }

  cost_filter {
    name   = "TagKeyValue"
    values = ["user:Project$${var.project_name}"]
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-budget"
  }
}

# SNS Topic for Cost Alerts
resource "aws_sns_topic" "cost_alerts" {
  name = "${var.project_name}-${var.environment}-cost-alerts"

  tags = {
    Name = "${var.project_name}-${var.environment}-cost-alerts"
  }
}

resource "aws_sns_topic_subscription" "cost_alerts_email" {
  topic_arn = aws_sns_topic.cost_alerts.arn
  protocol  = "email"
  endpoint  = var.budget_alert_email
}

# CloudWatch Alarm for Daily Spend
resource "aws_cloudwatch_metric_alarm" "daily_spend" {
  alarm_name          = "${var.project_name}-${var.environment}-daily-spend"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = "1"
  metric_name         = "EstimatedCharges"
  namespace           = "AWS/Billing"
  period              = "86400" # 24 hours
  statistic           = "Maximum"
  threshold           = "10" # $10/day = ~$300/month
  alarm_description   = "Alert if daily spend exceeds $10"
  alarm_actions       = [aws_sns_topic.cost_alerts.arn]

  dimensions = {
    Currency = "USD"
  }

  tags = {
    Name = "${var.project_name}-${var.environment}-daily-spend-alarm"
  }
}