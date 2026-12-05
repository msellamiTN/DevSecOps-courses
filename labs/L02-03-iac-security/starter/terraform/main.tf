terraform {
  required_version = ">= 1.5.0"
}

# Intentionally insecure training fixture. Never apply this configuration.
resource "aws_security_group" "training_api" {
  name        = "securebank-training-api"
  description = "Intentionally insecure local scanning fixture"
  vpc_id      = "vpc-00000000"

  ingress {
    description = "SSH exposed to the internet (training anti-pattern)"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
