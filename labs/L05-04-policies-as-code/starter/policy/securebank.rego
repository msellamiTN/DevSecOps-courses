package main

# Deny containers that do not run as non-root.
deny contains msg if {
	some c in input.spec.template.spec.containers
	not c.securityContext.runAsNonRoot
	msg := sprintf("container %q must set securityContext.runAsNonRoot=true", [c.name])
}

# TODO: add a rule denying images not pinned by digest
# TODO: add a rule denying containers with elevated securityContext capabilities
