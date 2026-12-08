
import os
import json
import time
import socket
import ipaddress
import sqlite3

from datetime import datetime
from urllib.parse import urlparse

import requests

from flask import (
    Flask,
    render_template,
    request,
    jsonify,
    redirect,
    url_for,
    flash,
    send_from_directory,
    Response,
    g
)

from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    login_required,
    logout_user,
    current_user
)

from flask_wtf.csrf import CSRFProtect

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from dotenv import load_dotenv

from prometheus_client import (
    Counter,
    Histogram,
    generate_latest,
    CONTENT_TYPE_LATEST
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "database.db")

app = Flask(__name__)

app.config["SECRET_KEY"] = os.getenv(
    "SECRET_KEY",
    "change-this-secret-key-before-deployment"
)

app.config["MAX_CONTENT_LENGTH"] = 20 * 1024

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.getenv("COOKIE_SECURE", "False").lower() == "true"
)


# --------------------------------------------------
# PROMETHEUS METRICS
# --------------------------------------------------

API_REQUESTS = Counter(
    "api_pulse_api_requests_total",
    "Total API tests executed by API Pulse",
    ["method", "result"]
)

API_RESPONSE_TIME = Histogram(
    "api_pulse_api_response_time_ms",
    "API test response time in milliseconds",
    ["method"],
    buckets=(
        10, 50, 100, 250, 500,
        1000, 2500, 5000, 10000,
        float("inf")
    )
)


# --------------------------------------------------
# CSRF AND LOGIN CONFIGURATION
# --------------------------------------------------

csrf = CSRFProtect(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"


# --------------------------------------------------
# PROMETHEUS REQUEST TIMING
# --------------------------------------------------

@app.before_request
def start_api_metrics_timer():

    if request.endpoint == "run_api_test":
        g.api_test_start_time = time.perf_counter()


@app.after_request
def record_api_metrics(response):

    if (
        request.endpoint == "run_api_test"
        and hasattr(g, "api_test_start_time")
    ):

        elapsed_ms = (
            time.perf_counter() - g.api_test_start_time
        ) * 1000

        data = request.get_json(silent=True) or {}

        method = str(
            data.get("method", "UNKNOWN")
        ).upper()

        if method not in ("GET", "POST"):
            method = "UNKNOWN"

        response_data = response.get_json(silent=True) or {}

        result = response_data.get("result")

        if result not in ("PASS", "FAIL"):
            result = "ERROR"

        API_REQUESTS.labels(
            method=method,
            result=result
        ).inc()

        API_RESPONSE_TIME.labels(
            method=method
        ).observe(elapsed_ms)

    return response


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db_connection():

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    return connection


def get_user_password_column(connection):

    columns = [
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(users)"
        ).fetchall()
    ]

    for candidate in (
        "password_hash",
        "password",
        "hashed_password",
        "password_digest"
    ):

        if candidate in columns:
            return candidate

    raise RuntimeError(
        "Could not find a password column in the existing users table."
    )


def initialize_database():

    connection = get_db_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT
        )
    """)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS test_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            url TEXT NOT NULL,
            method TEXT NOT NULL,
            status_code INTEGER,
            response_time REAL,
            result TEXT,
            response_body TEXT,
            error_message TEXT,
            created_at TEXT,
            user_id INTEGER
        )
    """)

    test_columns = [
        row["name"]
        for row in connection.execute(
            "PRAGMA table_info(test_results)"
        ).fetchall()
    ]

    if "user_id" not in test_columns:

        connection.execute(
            "ALTER TABLE test_results ADD COLUMN user_id INTEGER"
        )

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_test_results_user_id
        ON test_results(user_id)
    """)

    connection.commit()
    connection.close()


initialize_database()


# --------------------------------------------------
# USER MODEL
# --------------------------------------------------

class User(UserMixin):

    def __init__(self, user_id, name, email):

        self.id = str(user_id)
        self.name = name
        self.email = email


@login_manager.user_loader
def load_user(user_id):

    connection = get_db_connection()

    user = connection.execute(
        "SELECT id, name, email FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    connection.close()

    if user:

        return User(
            user["id"],
            user["name"],
            user["email"]
        )

    return None


# --------------------------------------------------
# URL SECURITY VALIDATION
# --------------------------------------------------

def validate_url(url):
    """
    Basic URL validation for a local/demo application.

    DNS checks do not fully prevent DNS rebinding.
    Do not expose arbitrary URL testing publicly without
    appropriate outbound network restrictions.
    """

    if not isinstance(url, str) or not url.strip():

        return False, "Please enter a URL."

    url = url.strip()

    try:

        parsed = urlparse(url)

        if parsed.scheme not in ("http", "https"):

            return False, "Only HTTP and HTTPS URLs are allowed."

        if not parsed.hostname:

            return False, "Invalid URL."

        if parsed.username or parsed.password:

            return False, "URLs containing credentials are not allowed."

        if parsed.port not in (None, 80, 443):

            return False, "Only standard HTTP and HTTPS ports are allowed."

        hostname = parsed.hostname.rstrip(".").lower()

        blocked_names = {
            "localhost",
            "localhost.localdomain",
            "metadata.google.internal",
            "metadata"
        }

        if hostname in blocked_names or hostname.endswith(".localhost"):

            return False, "Localhost URLs are not allowed."

        if hostname.endswith(".local") or hostname.endswith(".internal"):

            return False, "Internal hostnames are not allowed."

        try:

            addresses = {
                item[4][0]
                for item in socket.getaddrinfo(
                    hostname,
                    parsed.port or (
                        443 if parsed.scheme == "https" else 80
                    ),
                    type=socket.SOCK_STREAM
                )
            }

        except socket.gaierror:

            return False, "Could not resolve the hostname."

        if not addresses:

            return False, "No IP addresses found for the hostname."

        for address in addresses:

            ip = ipaddress.ip_address(address)

            if not ip.is_global:

                return False, "Private or non-public IP addresses are blocked."

        return True, url

    except ValueError:

        return False, "Invalid URL or port."

    except Exception:

        return False, "URL validation failed."


# --------------------------------------------------
# SAVE TEST RESULT
# --------------------------------------------------

def save_test_result(
    url,
    method,
    status_code,
    response_time,
    result,
    response_body,
    error_message
):

    connection = get_db_connection()

    connection.execute("""
        INSERT INTO test_results (
            url,
            method,
            status_code,
            response_time,
            result,
            response_body,
            error_message,
            created_at,
            user_id
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        url,
        method,
        status_code,
        response_time,
        result,
        response_body,
        error_message,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        int(current_user.id)
    ))

    connection.commit()
    connection.close()


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    if current_user.is_authenticated:

        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if current_user.is_authenticated:

        return redirect(url_for("dashboard"))

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:

            flash("Please fill in all fields.", "danger")

            return redirect(url_for("register"))

        if len(password) < 8:

            flash(
                "Password must contain at least 8 characters.",
                "danger"
            )

            return redirect(url_for("register"))

        connection = get_db_connection()

        try:

            password_column = get_user_password_column(connection)

            password_hash = generate_password_hash(password)

            connection.execute(
                f"""
                INSERT INTO users (
                    name,
                    email,
                    "{password_column}",
                    created_at
                )
                VALUES (?, ?, ?, ?)
                """,
                (
                    name,
                    email,
                    password_hash,
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                )
            )

            connection.commit()

            flash(
                "Account created successfully. Please log in.",
                "success"
            )

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            flash(
                "An account with this email already exists.",
                "danger"
            )

        except Exception:

            app.logger.exception("Registration failed")

            flash(
                "Registration failed. Please try again.",
                "danger"
            )

        finally:

            connection.close()

    return render_template("register.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if current_user.is_authenticated:

        return redirect(url_for("dashboard"))

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()

        try:

            password_column = get_user_password_column(connection)

            user_data = connection.execute(
                f"""
                SELECT
                    id,
                    name,
                    email,
                    "{password_column}" AS stored_hash
                FROM users
                WHERE email = ?
                """,
                (email,)
            ).fetchone()

            if user_data and check_password_hash(
                user_data["stored_hash"],
                password
            ):

                user = User(
                    user_data["id"],
                    user_data["name"],
                    user_data["email"]
                )

                login_user(user)

                return redirect(url_for("dashboard"))

            flash("Invalid email or password.", "danger")

        except Exception:

            app.logger.exception("Login failed")

            flash("Login failed. Please try again.", "danger")

        finally:

            connection.close()

    return render_template("login.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout", methods=["POST"])
@login_required
def logout():

    logout_user()

    flash("You have been logged out.", "success")

    return redirect(url_for("login"))


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
@app.route("/index")
@app.route("/home")
@login_required
def dashboard():

    connection = get_db_connection()

    tests = connection.execute("""
        SELECT *
        FROM test_results
        WHERE user_id = ?
        ORDER BY id DESC
    """, (int(current_user.id),)).fetchall()

    total_tests = len(tests)

    successful_tests = sum(
        1 for test in tests if test["result"] == "PASS"
    )

    failed_tests = total_tests - successful_tests

    response_times = [
        test["response_time"]
        for test in tests
        if test["response_time"] is not None
    ]

    avg_response_time = (
        round(sum(response_times) / len(response_times), 3)
        if response_times else 0
    )

    connection.close()

    return render_template(
        "index.html",
        tests=tests,
        total_tests=total_tests,
        successful_tests=successful_tests,
        failed_tests=failed_tests,
        avg_response_time=avg_response_time
    )


# --------------------------------------------------
# RUN API TEST
# --------------------------------------------------

@app.route("/api/run", methods=["POST"])
@login_required
def run_api_test():

    data = request.get_json(silent=True)

    if not isinstance(data, dict):

        return jsonify({
            "success": False,
            "error": "Invalid JSON request."
        }), 400

    url = data.get("url", "").strip()

    method = data.get("method", "GET").upper()

    if method not in ("GET", "POST"):

        return jsonify({
            "success": False,
            "error": "Only GET and POST methods are supported."
        }), 400

    valid, validation_result = validate_url(url)

    if not valid:

        return jsonify({
            "success": False,
            "error": validation_result
        }), 400

    url = validation_result

    body = data.get("body", {})

    if method == "POST":

        if isinstance(body, str):

            try:

                body = json.loads(body)

            except json.JSONDecodeError:

                return jsonify({
                    "success": False,
                    "error": "POST body must contain valid JSON."
                }), 400

        if not isinstance(body, (dict, list)):

            return jsonify({
                "success": False,
                "error": "POST body must be a JSON object or array."
            }), 400

        if len(json.dumps(body).encode("utf-8")) > 10000:

            return jsonify({
                "success": False,
                "error": "Request body is too large."
            }), 400

    start_time = time.perf_counter()

    status_code = None
    response_body = ""
    error_message = None
    result = "FAIL"

    try:

        headers = {
            "User-Agent": "API-Pulse/1.0",
            "Accept": "application/json, text/plain, */*"
        }

        with requests.request(
            method=method,
            url=url,
            json=body if method == "POST" else None,
            headers=headers,
            timeout=(5, 15),
            allow_redirects=False,
            stream=True
        ) as response:

            status_code = response.status_code

            content = bytearray()

            for chunk in response.iter_content(chunk_size=8192):

                if not chunk:
                    continue

                content.extend(chunk)

                if len(content) > 1024 * 1024:

                    raise ValueError(
                        "Response exceeded the 1 MB limit."
                    )

            response_body = content.decode(
                response.encoding or "utf-8",
                errors="replace"
            )[:10000]

            if 200 <= status_code < 300:

                result = "PASS"

            else:

                result = "FAIL"

    except requests.exceptions.Timeout:

        error_message = "Request timed out."

    except requests.exceptions.ConnectionError:

        error_message = "Could not connect to the API."

    except requests.exceptions.RequestException:

        error_message = (
            "An error occurred while sending the request."
        )

    except ValueError as error:

        error_message = str(error)

    except Exception:

        app.logger.exception("API test failed")

        error_message = "An unexpected error occurred."

    response_time = round(
        (time.perf_counter() - start_time) * 1000,
        2
    )

    if error_message:

        result = "FAIL"

    save_test_result(
        url,
        method,
        status_code,
        response_time,
        result,
        response_body,
        error_message
    )

    return jsonify({
        "success": True,
        "url": url,
        "method": method,
        "status_code": status_code,
        "response_time": response_time,
        "result": result,
        "response_body": response_body,
        "error_message": error_message
    })


# --------------------------------------------------
# TEST DETAILS
# --------------------------------------------------

@app.route("/test/<int:test_id>")
@login_required
def test_details(test_id):

    connection = get_db_connection()

    test = connection.execute("""
        SELECT *
        FROM test_results
        WHERE id = ? AND user_id = ?
    """, (
        test_id,
        int(current_user.id)
    )).fetchone()

    connection.close()

    if not test:

        flash("Test record not found.", "danger")

        return redirect(url_for("dashboard"))

    return render_template(
        "test_details.html",
        test=test
    )


# --------------------------------------------------
# NEWMAN HTML REPORT
# --------------------------------------------------

@app.route("/newman-report")
@login_required
def newman_report():

    report_directory = os.path.join(
        BASE_DIR,
        "reports"
    )

    report_file = os.path.join(
        report_directory,
        "newman-report.html"
    )

    if not os.path.isfile(report_file):

        flash(
            "Newman report not found. Run the Newman collection first.",
            "warning"
        )

        return redirect(url_for("dashboard"))

    return send_from_directory(
        report_directory,
        "newman-report.html"
    )


# --------------------------------------------------
# PROMETHEUS METRICS ENDPOINT
# --------------------------------------------------

@app.route("/metrics")
def prometheus_metrics():

    return Response(
        generate_latest(),
        mimetype=CONTENT_TYPE_LATEST
    )


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(413)
def request_too_large(error):

    return jsonify({
        "success": False,
        "error": "Request is too large."
    }), 413


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
    host=os.environ.get("FLASK_HOST", "127.0.0.1"),
    port=5001,
    debug=False
)
