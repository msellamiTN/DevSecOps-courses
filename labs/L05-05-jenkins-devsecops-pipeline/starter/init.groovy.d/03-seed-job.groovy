import jenkins.model.Jenkins
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.job.properties.PipelineTriggersJobProperty
import org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import hudson.plugins.git.GitSCM
import hudson.plugins.git.UserRemoteConfig
import hudson.plugins.git.BranchSpec
import hudson.triggers.SCMTrigger

// Two jobs, two consumption models — Jenkins-as-Code, no manual UI clicks:
//
//   securebank-release     → inline script synced from practice/Jenkinsfile
//                            (edit file → `compose restart` → job updated)
//   securebank-release-scm → Pipeline script from SCM on file://$REPO_ROOT,
//                            polled every 2 min → a real COMMIT-TRIGGERED
//                            pipeline: `git add -f practice/Jenkinsfile &&
//                            git commit` on the practice branch fires a build.

def repo = System.getenv('REPO_ROOT')
def jenkinsfilePath = 'labs/L05-05-jenkins-devsecops-pipeline/practice/Jenkinsfile'
def jenkinsfile = new File("${repo}/${jenkinsfilePath}")
def jenkins = Jenkins.instance

// --- Job 1: inline script, refreshed from the file on every boot ----------
def inline = jenkins.getItem('securebank-release')
if (jenkinsfile.isFile()) {
    if (!inline) {
        inline = new WorkflowJob(jenkins, 'securebank-release')
        jenkins.add(inline, 'securebank-release')
        println "init.groovy: job 'securebank-release' created"
    }
    inline.definition = new CpsFlowDefinition(jenkinsfile.text, true)   // sandboxed
    inline.save()
    println "init.groovy: 'securebank-release' script synced from ${jenkinsfile.path}"
} else {
    println "init.groovy: ${jenkinsfile.path} missing — inline seed skipped"
}

// --- Job 2: SCM-backed, commit-triggered -----------------------------------
def scm = jenkins.getItem('securebank-release-scm')
if (!scm) {
    scm = new WorkflowJob(jenkins, 'securebank-release-scm')
    jenkins.add(scm, 'securebank-release-scm')
}
def git = new GitSCM(
    [new UserRemoteConfig("file://${repo}", null, null, null)],
    [new BranchSpec('*/practice/L05-05')],
    false, [], null, null, [])
scm.definition = new CpsScmFlowDefinition(git, jenkinsfilePath)
scm.addProperty(new PipelineTriggersJobProperty([new SCMTrigger('H/2 * * * *')]))
scm.save()
println "init.groovy: 'securebank-release-scm' bound to file://${repo} (pollSCM H/2)"
