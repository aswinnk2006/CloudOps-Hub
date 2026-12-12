pipeline {
    agent any

    options {
        timestamps()
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Install Dependencies') {
            steps {
                sh '''
                    python3 -m venv .venv
                    .venv/bin/python -m pip install --upgrade pip
                    .venv/bin/python -m pip install -r app/requirements.txt bandit
                '''
            }
        }

        stage('Python Tests') {
            steps {
                sh '''
                    .venv/bin/python -m pytest app/tests -v
                '''
            }
        }

        stage('Security Scan') {
            steps {
                sh '''
                    .venv/bin/python -m bandit -r app -x app/tests -f txt
                '''
            }
        }

        stage('Docker Build') {
            steps {
                sh '''
                    docker build -t cloudops-hub-jenkins:latest -f docker/Dockerfile .
                    docker image inspect cloudops-hub-jenkins:latest
                '''
            }
        }
    }

    post {
        success {
            echo 'CloudOps Hub Jenkins Pipeline SUCCESS!'
        }

        failure {
            echo 'CloudOps Hub Jenkins Pipeline FAILED!'
        }

        always {
            echo 'Jenkins Pipeline Execution Completed'
        }
    }
}