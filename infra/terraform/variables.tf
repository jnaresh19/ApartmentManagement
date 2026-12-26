variable "aws_region" {
  type    = string
  default = "ap-south-1"
}

variable "name_prefix" {
  type    = string
  default = "apm"
}

variable "lambda_zip_path" {
  type    = string
  default = "../../build/lambda.zip"
}

variable "cloudfront_price_class" {
  type    = string
  default = "PriceClass_100"
}

variable "log_retention_days" {
  type    = number
  default = 7
}
variable "enable_point_in_time_recovery" {
  type        = bool
  default     = false
  description = "Optional DynamoDB recovery feature; enabling it can add cost."
}
