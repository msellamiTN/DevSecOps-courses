import jenkins.model.Jenkins
import hudson.security.FullControlOnceLoggedInAuthorizationStrategy
import hudson.security.HudsonPrivateSecurityRealm
import jenkins.model.JenkinsLocationConfiguration

def jenkins = Jenkins.get()

// Lab-only static account — production: SSO/LDAP, role-based matrix.
if (!(jenkins.getSecurityRealm() instanceof HudsonPrivateSecurityRealm)) {
    def realm = new HudsonPrivateSecurityRealm(false)
    realm.createAccount('admin', 'admin')
    jenkins.setSecurityRealm(realm)
}

if (!(jenkins.getAuthorizationStrategy() instanceof FullControlOnceLoggedInAuthorizationStrategy)) {
    def strategy = new FullControlOnceLoggedInAuthorizationStrategy()
    strategy.setAllowAnonymousRead(false)
    jenkins.setAuthorizationStrategy(strategy)
}

JenkinsLocationConfiguration.get().setUrl('http://127.0.0.1:8080/')

jenkins.save()
