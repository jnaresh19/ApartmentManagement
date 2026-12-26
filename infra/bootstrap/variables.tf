variable "aws_region" {
  type    = string
  default = "ap-south-1"
}

variable "state_bucket_prefix" {
  type    = string
  default = "apm-tfstate"
}

variable "github_role_name" {
  type    = string
  default = "apm-github-deploy"
}

variable "github_owner" {
  type        = string
  description = "GitHub user or organization that owns the repository."
}

variable "github_repository" {
  type        = string
  description = "Repository name, without owner."
}
