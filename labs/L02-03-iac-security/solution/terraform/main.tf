terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

variable "vpc_id" {
  description = "VPC ID supplied by the deployment environment."
  type        = string
}

resource "aws_security_group" "securebank_api" {
  name        = "securebank-api"
  description = "Private API ingress from the application subnet only"
  vpc_id      = var.vpc_id

  ingress {
    description = "Application traffic from the trusted application subnet"
    from_port   = 8080
    to_port     = 8080
    protocol    = "tcp"
    cidr_blocks = ["10.20.0.0/16"]
  }

  egress {
    description = "HTTPS to approved internal services only"
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.20.0.0/16"]
  }

  tags = {
    Application = "SecureBank"
    ManagedBy   = "Terraform"
  }
}
