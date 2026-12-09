import jenkins.model.Jenkins

// The controller is orchestration-only. All builds must run on an agent.
Jenkins.instance.setNumExecutors(0)
Jenkins.instance.save()
println("Data2AI: built-in controller executors disabled")
