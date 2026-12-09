ARG JENKINS_BASE_IMAGE=jenkins/jenkins:2.580.3-lts-jdk21
FROM ${JENKINS_BASE_IMAGE}

# Plugin versions in plugins.txt are intentionally a starter catalog.
# Resolve/test/lock transitive plugin versions for a controlled cohort release.
COPY plugins.txt /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt

COPY init.groovy.d/ /usr/share/jenkins/ref/init.groovy.d/
USER jenkins
