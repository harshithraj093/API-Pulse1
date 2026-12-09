# 🚀 API Pulse
### Web-Based Automated API Testing and Performance Reporting System Using Postman and Newman

## 📌 Project Overview

API Pulse is a web-based API testing and performance reporting system developed using Python and Flask.

The application allows users to register, log in, test APIs, view API responses, measure response times, and maintain a history of their API testing activities.

It integrates DevOps tools to support automated API testing, containerization, continuous integration, code quality analysis, and application monitoring.

## 🎯 Objectives

- Simplify API testing through a web-based interface.
- Automate API testing using Postman and Newman.
- Measure API response time and status codes.
- Maintain API testing history using SQLite.
- Generate automated HTML test reports.
- Monitor application performance using Prometheus and Grafana.
- Improve code quality using SonarQube.
- Automate code checks using GitHub Actions.

## ✨ Features

- User Registration and Login
- Secure Password Hashing
- API Testing using GET and POST methods
- API Response Status Code Checking
- API Response Time Measurement
- PASS and FAIL Test Results
- API Testing History
- Detailed API Test Reports
- Postman Collection Integration
- Newman Automated Test Execution
- HTML Test Report Generation
- Docker Containerization
- GitHub Actions CI Workflow
- SonarQube Code Quality Analysis
- Prometheus Application Monitoring
- Grafana Performance Dashboard

## 🛠️ Technologies Used

### Frontend
- HTML
- CSS
- JavaScript

### Backend
- Python
- Flask

### Database
- SQLite

### API Testing Tools
- Postman
- Newman

### DevOps Tools
- Docker
- GitHub Actions
- SonarQube
- Prometheus
- Grafana

## 🏗️ System Architecture

The project follows this workflow:

1. Users access the API Pulse web application.
2. Users register and log in.
3. Users enter API URLs and select HTTP methods.
4. Flask processes API requests and records test results.
5. SQLite stores API testing history.
6. Postman is used to create and manage API test collections.
7. Newman executes Postman collections and generates HTML reports.
8. Docker runs the application and supporting services in containers.
9. GitHub Actions performs automated code checks.
10. SonarQube analyzes source code quality.
11. Prometheus collects application performance metrics.
12. Grafana displays monitoring information through dashboards.

## ⚙️ Installation and Setup

### Prerequisites

Install the following tools:

- Python 3.12 or later
- Node.js and npm
- Docker Desktop
- Git
- Postman
- SonarScanner CLI

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/API-Pulse.git
```

Move into the project directory:

```bash
cd API-Pulse
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the root directory.

Add the required Flask configuration, including a secure secret key.

**Important:** Never upload your actual `.env` file or secret keys to GitHub.

### 5. Run the Application

```bash
python app.py
```

Open your browser:

```text
http://localhost:5001
```

## 🐳 Docker Setup

Make sure Docker Desktop is running.

Build and start the application and supporting services:

```bash
docker compose up -d --build
```

To check running containers:

```bash
docker compose ps
```

To stop the containers:

```bash
docker compose down
```

## 🧪 Postman and Newman Testing

Import the Postman collection from:

```text
postman/API-Pulse.postman_collection.json
```

Run the collection using Newman:

```bash
newman run postman/API-Pulse.postman_collection.json
```

Generate an HTML report:

```bash
newman run postman/API-Pulse.postman_collection.json -r htmlextra --reporter-htmlextra-export reports/newman-report.html
```

The HTML report contains API test execution results and assertion details.

## 🔄 GitHub Actions

GitHub Actions is configured to perform automated checks when code is pushed to the repository or when a pull request is created.

The workflow checks:

- Python dependencies
- Python syntax
- Dockerfile availability
- SonarQube configuration
- Postman collection availability

## 🔍 SonarQube Code Analysis

SonarQube is used to analyze the project's source code.

It helps identify:

- Potential bugs
- Code quality issues
- Security weaknesses
- Maintainability problems

The project analysis is configured using:

```text
sonar-project.properties
```

## 📊 Prometheus and Grafana Monitoring

### Prometheus

Prometheus collects application metrics such as:

- Total API tests
- PASS and FAIL results
- API response time

Prometheus URL:

```text
http://localhost:9090
```

### Grafana

Grafana visualizes the metrics collected by Prometheus.

It provides dashboards for monitoring API testing performance.

Grafana URL:

```text
http://localhost:3000
```

## 📁 Project Structure

```text
API-Pulse/
│
├── app.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── .gitignore
├── .env
├── sonar-project.properties
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   └── test_details.html
│
├── static/
│   ├── style.css
│   └── script.js
│
├── postman/
│   ├── API-Pulse.postman_collection.json
│   └── API-Pulse-Local.postman_environment.json
│
├── prometheus/
│   └── prometheus.yml
│
├── reports/
│   └── newman-report.html
│
└── .github/
    └── workflows/
        └── ci.yml
```

*Note: The structure above represents the main project components. Actual files may vary.*

## 🔐 Security

- Passwords are stored using secure password hashing.
- Flask secret keys are configured through environment variables.
- CSRF protection is implemented.
- HTTP-only cookies are configured.
- API URL validation is implemented to restrict unsafe targets.
- Sensitive configuration files should not be committed to GitHub.

## 🚀 Future Enhancements

- Support for additional HTTP methods.
- Advanced API performance analytics.
- Scheduled API testing.
- Email notifications for failed tests.
- Advanced reporting and export options.
- Enhanced CI/CD automation.

## 👨‍💻 Contributors

This project is developed as an academic and resume showcase project.

Contributions, suggestions, and improvements are welcome.

## 📜 License

This project is intended for educational and demonstration purposes.
