variable "aws_region" {
  description = "AWS region used for the demo resources."
  type        = string
  default     = "us-east-1"
}

variable "use_localstack" {
  description = "Route AWS provider calls to the LocalStack endpoint."
  type        = bool
  default     = true
}

variable "localstack_endpoint" {
  description = "LocalStack edge endpoint."
  type        = string
  default     = "http://localhost:4566"
}

variable "project_name" {
  description = "Prefix used to name provisioned lab resources."
  type        = string
  default     = "platform-lab"
}
