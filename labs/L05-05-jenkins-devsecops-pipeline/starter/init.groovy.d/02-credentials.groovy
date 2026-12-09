import com.cloudbees.plugins.credentials.CredentialsScope
import com.cloudbees.plugins.credentials.SystemCredentialsProvider
import com.cloudbees.plugins.credentials.domains.Domain
import jenkins.model.Jenkins
import org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl
import org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl
import hudson.util.Secret
import hudson.util.SecretBytes

// Seed credentials from env vars at boot — Jenkins-as-Code: no manual UI
// clicks. Values come from compose env, NEVER from this file's contents.
def env = System.getenv()
def store = Jenkins.instance.getExtensionList(SystemCredentialsProvider)[0].store

def addOnce = { String id, def cred ->
    if (store.getCredentials(Domain.global()).every { it.id != id }) {
        store.addCredentials(Domain.global(), cred)
        println "init.groovy: credential '${id}' created"
    }
}

if (env.VAULT_TOKEN?.trim()) {
    addOnce('vault-token', new StringCredentialsImpl(
        CredentialsScope.GLOBAL, 'vault-token', 'Vault auth token (lab)', Secret.fromString(env.VAULT_TOKEN)))
} else {
    println "init.groovy: VAULT_TOKEN unset — create the 'vault-token' credential manually (README Task 2)"
}

// Optional: point COSIGN_KEY_PATH at a cosign.key file reachable inside the
// container (the repo is mounted at the same absolute path).
def cosignPath = env.COSIGN_KEY_PATH
if (cosignPath?.trim() && new File(cosignPath).isFile()) {
    addOnce('cosign-key', new FileCredentialsImpl(
        CredentialsScope.GLOBAL, 'cosign-key', 'Cosign private key (lab)',
        'cosign.key', SecretBytes.fromBytes(new File(cosignPath).bytes)))
} else {
    println "init.groovy: COSIGN_KEY_PATH unset/missing — create the 'cosign-key' credential manually (README Task 2)"
}

// Optional: Dependency-Track API key — the Observability stage uploads each
// build's CycloneDX SBOM with it (Administration → Teams → Automation).
if (env.DTRACK_API_KEY?.trim()) {
    addOnce('dtrack-api-key', new StringCredentialsImpl(
        CredentialsScope.GLOBAL, 'dtrack-api-key', 'Dependency-Track API key (lab)', Secret.fromString(env.DTRACK_API_KEY)))
} else {
    println "init.groovy: DTRACK_API_KEY unset — create the 'dtrack-api-key' credential manually or the Observability stage will fail closed"
}
