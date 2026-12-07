package main

deny contains msg if {
	some c in input.spec.template.spec.containers
	not c.securityContext.runAsNonRoot
	msg := sprintf("container %q must set securityContext.runAsNonRoot=true", [c.name])
}

deny contains msg if {
	some c in input.spec.template.spec.containers
	not contains(c.image, "@sha256:")
	msg := sprintf("container %q image %q must be pinned by digest (@sha256:)", [c.name, c.image])
}

deny contains msg if {
	some c in input.spec.template.spec.containers
	c.securityContext.privileged
	msg := sprintf("container %q must not run privileged", [c.name])
}
