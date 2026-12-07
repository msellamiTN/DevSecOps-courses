package agent.tools

# The gateway decides every tool call; the agent only asks.
# Default deny: a tool not explicitly allowed for the task is refused.
default allow := false

allowed := {
	"review-pr": {"git_read", "comment", "open_pr"},
	"triage": {"git_read"},
}

allow if {
	input.tool in allowed[input.task]
}

deny_reason := "tool not allowed for task" if {
	not allow
}
