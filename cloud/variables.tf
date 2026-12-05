variable "aws_region" {
  description = "AWS deployment region"
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Unique project resource prefix"
  type        = string
  default     = "revailo-takeoff"
}
