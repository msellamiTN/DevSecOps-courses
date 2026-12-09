import com.cloudbees.plugins.credentials.CredentialsScope
import com.cloudbees.plugins.credentials.SystemCredentialsProvider
import com.cloudbees.plugins.credentials.domains.Domain
import jenkins.model.Jenkins
import hudson.util.Secret

// Seed credentials from env vars at boot — Jenkins-as-Code: no manual UI
// clicks. Values come from compose env, NEVER from this file's contents.
// No compile-time imports of plain-credentials classes: resolved dynamically
// below so a version difference degrades one credential, never the whole script.
def env = System.getenv()
def store = Jenkins.instance.getExtensionList(SystemCredentialsProvider)[0].store

def addOnce = { String id, def cred ->
    if (store.getCredentials(Domain.global()).every { it.id != id }) {
        store.addCredentials(Domain.global(), cred)
        println "init.groovy: credential '${id}' created"
    }
}

def newStringCred = { String id, String desc, String value ->
    def cls = Class.forName('org.jenkinsci.plugins.plaincredentials.impl.StringCredentialsImpl')
    cls.newInstance(CredentialsScope.GLOBAL, id, desc, Secret.fromString(value))
}

if (env.VAULT_TOKEN?.trim()) {
    addOnce('vault-token', newStringCred('vault-token', 'Vault auth token (lab)', env.VAULT_TOKEN))
} else {
    println "init.groovy: VAULT_TOKEN unset — create the 'vault-token' credential manually (README Task 2)"
}

// Optional: point COSIGN_KEY_PATH at a cosign.key file reachable inside the
// container (the repo is mounted at the same absolute path).
def cosignPath = env.COSIGN_KEY_PATH
if (cosignPath?.trim() && new File(cosignPath).isFile()) {
    try {
        def fileCls  = Class.forName('org.jenkinsci.plugins.plaincredentials.impl.FileCredentialsImpl')
        def bytesCls = Class.forName('hudson.util.SecretBytes')
        addOnce('cosign-key', fileCls.newInstance(
            CredentialsScope.GLOBAL, 'cosign-key', 'Cosign private key (lab)',
            'cosign.key', bytesCls.fromBytes(new File(cosignPath).bytes)))
    } catch (Throwable t) {
        println "init.groovy: cosign-key seed failed (${t.message}) — create the credential manually"
    }
} else {
    println "init.groovy: COSIGN_KEY_PATH unset/missing — create the 'cosign-key' credential manually (README Task 2)"
}

// Optional: Dependency-Track API key — the Observability stage uploads each
// build's CycloneDX SBOM with it (Administration → Teams → Automation).
if (env.DTRACK_API_KEY?.trim()) {
    addOnce('dtrack-api-key', newStringCred('dtrack-api-key', 'Dependency-Track API key (lab)', env.DTRACK_API_KEY))
} else {
    println "init.groovy: DTRACK_API_KEY unset — create the 'dtrack-api-key' credential manually or the Observability stage will fail closed"
}
