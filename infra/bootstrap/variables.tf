variable "aws_region" {
  type    = string
  default = "ap-south-2"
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

variable "github_owner_id" {
  type        = string
  description = "Immutable GitHub owner ID used in the OIDC subject claim."
}

variable "github_repository_id" {
  type        = string
  description = "Immutable GitHub repository ID used in the OIDC subject claim."
}
