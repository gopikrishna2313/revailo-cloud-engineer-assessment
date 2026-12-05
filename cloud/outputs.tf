output "state_machine_arn" {
  description = "Step Functions state machine ARN"
  value       = aws_sfn_state_machine.takeoff.arn
}

output "lambda_function_arn" {
  description = "Page worker Lambda ARN"
  value       = aws_lambda_function.page_worker.arn
}

output "dynamodb_table_name" {
  description = "DynamoDB results table"
  value       = aws_dynamodb_table.results.name
}
