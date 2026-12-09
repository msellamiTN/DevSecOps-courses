import jenkins.model.Jenkins
import org.jenkinsci.plugins.workflow.job.WorkflowJob
import org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition

// Seed the pipeline job from practice/Jenkinsfile on every boot: edit the file,
// `docker compose restart`, and the job picks up the hardened version — the
// Jenkins-as-Code alternative to pasting into the UI.
def repo = System.getenv('REPO_ROOT')
def jenkinsfile = new File("${repo}/labs/L05-05-jenkins-devsecops-pipeline/practice/Jenkinsfile")
def jenkins = Jenkins.instance
def job = jenkins.getItem('securebank-release')

if (jenkinsfile.isFile()) {
    if (!job) {
        job = new WorkflowJob(jenkins, 'securebank-release')
        jenkins.add(job, 'securebank-release')
        println "init.groovy: job 'securebank-release' created"
    }
    job.definition = new CpsFlowDefinition(jenkinsfile.text, true)   // sandboxed
    job.save()
    println "init.groovy: job script synced from ${jenkinsfile.path}"
} else {
    println "init.groovy: ${jenkinsfile.path} missing — seeding skipped; create it or paste the script in the job UI"
}
