
from flask import (
    Flask,
    request,
    jsonify,
    send_file,
    session,
    redirect,
    url_for,
    render_template_string
)

from flask_mail import Mail, Message
from groq import Groq

import sqlite3
import os
import mimetypes
import json

from datetime import datetime
from functools import wraps
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# --------------------------------
# FLASK APPLICATION
# --------------------------------
mimetypes.add_type("text/css", ".css")
app = Flask(__name__, static_folder="static", static_url_path="/static")

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=False,
    MAX_CONTENT_LENGTH=1 * 1024 * 1024
)
limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    storage_uri="memory://"
)
app.secret_key = os.environ.get("FLASK_SECRET_KEY")

DATABASE = os.path.join(app.root_path, "enquiries.db")


# --------------------------------
# ADMIN LOGIN SETTINGS
# --------------------------------

ADMIN_USERNAME = os.environ.get("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD")


# --------------------------------
# EMAIL CONFIGURATION
# --------------------------------

MAIL_USERNAME = (os.environ.get("MAIL_USERNAME") or "").strip()
MAIL_PASSWORD = (os.environ.get("MAIL_PASSWORD") or "").strip()
ADMIN_EMAIL = (os.environ.get("ADMIN_EMAIL") or "").strip()

app.config.update(
    MAIL_SERVER="smtp.gmail.com",
    MAIL_PORT=465,
    MAIL_USE_TLS=False,
    MAIL_USE_SSL=True,
    MAIL_USERNAME=MAIL_USERNAME,
    MAIL_PASSWORD=MAIL_PASSWORD,
    MAIL_DEFAULT_SENDER=MAIL_USERNAME,
    MAIL_DEBUG=False,
    MAIL_SUPPRESS_SEND=False,
    MAIL_TIMEOUT=30
)

mail = Mail(app)


# --------------------------------
# GROQ AI CONFIGURATION
# --------------------------------

GROQ_API_KEY = os.environ.get("GROQ_API_KEY")

groq_client = (
    Groq(api_key=GROQ_API_KEY)
    if GROQ_API_KEY
    else None
)

AI_MODEL = "openai/gpt-oss-120b"


# --------------------------------
# CHECK REQUIRED SECURITY SETTINGS
# --------------------------------

if not app.secret_key:
    raise RuntimeError(
        "FLASK_SECRET_KEY environment variable is missing."
    )

if not ADMIN_PASSWORD:
    raise RuntimeError(
        "ADMIN_PASSWORD environment variable is missing."
    )


# --------------------------------
# EMAIL STATUS CHECK
# --------------------------------

def check_email_configuration():

    missing = []

    if not MAIL_USERNAME:
        missing.append("MAIL_USERNAME")

    if not MAIL_PASSWORD:
        missing.append("MAIL_PASSWORD")

    if not ADMIN_EMAIL:
        missing.append("ADMIN_EMAIL")

    if missing:
        print(
            "EMAIL CONFIGURATION WARNING: Missing "
            + ", ".join(missing)
        )
        return False

    print("EMAIL CONFIGURATION: Ready")
    return True


# --------------------------------
# SEND EMAIL FUNCTION
# --------------------------------

def send_notification_email(message, email_type):

    if not MAIL_USERNAME or not MAIL_PASSWORD:
        print(
            f"{email_type} EMAIL FAILED: "
            "Gmail username or App Password is missing."
        )
        return False

    try:

        with mail.connect() as connection:
            connection.send(message)

        print(f"{email_type} EMAIL SENT SUCCESSFULLY")
        return True

    except Exception as error:

        print(
            f"{email_type} EMAIL FAILED: "
            f"{type(error).__name__}: {error}"
        )
        print(
            "EMAIL TROUBLESHOOTING: Check Gmail App Password, "
            "recipient address, internet connection, and whether "
            "your network allows SMTP over port 465."
        )
        return False


# --------------------------------
# DATABASE SETUP AND MIGRATION
# --------------------------------

def init_db():

    conn = sqlite3.connect(DATABASE)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            message TEXT NOT NULL,
            created_at TEXT NOT NULL,
            category TEXT DEFAULT 'Needs review',
            ai_response TEXT DEFAULT '',
            response_status TEXT DEFAULT 'Pending',
            response_sent_at TEXT DEFAULT ''
        )
    """)

    columns = [
        row[1]
        for row in conn.execute(
            "PRAGMA table_info(enquiries)"
        ).fetchall()
    ]

    if "category" not in columns:
        conn.execute("""
            ALTER TABLE enquiries
            ADD COLUMN category TEXT DEFAULT 'Needs review'
        """)

    if "ai_response" not in columns:
        conn.execute("""
            ALTER TABLE enquiries
            ADD COLUMN ai_response TEXT DEFAULT ''
        """)

    if "response_status" not in columns:
        conn.execute("""
            ALTER TABLE enquiries
            ADD COLUMN response_status TEXT DEFAULT 'Pending'
        """)

    if "response_sent_at" not in columns:
        conn.execute("""
            ALTER TABLE enquiries
            ADD COLUMN response_sent_at TEXT DEFAULT ''
        """)

    conn.commit()
    conn.close()


# --------------------------------
# AI CUSTOMER SUPPORT FUNCTION
# --------------------------------

def analyze_enquiry(name, message):

    fallback = {
        "category": "Needs human review",
        "response": (
            f"Hello {name}, thank you for contacting us. "
            "We have received your enquiry and our support "
            "team will review it and get back to you."
        )
    }

    print("AI FUNCTION CALLED")
    print("GROQ CLIENT AVAILABLE:", groq_client is not None)

    if not groq_client:
        print("Groq API key is not configured.")
        return fallback

    try:

        completion = groq_client.chat.completions.create(
            model=AI_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": """
You are a professional customer support assistant
working for a business.

Your job is to understand customer enquiries,
classify them correctly, and generate helpful,
polite and professional responses.

Choose exactly ONE category from these options:

- General Enquiry
- Product Question
- Payment Issue
- Technical Support
- Complaint
- Order or Delivery
- Other

IMPORTANT RESPONSE RULES:

1. Always address the customer's actual concern.

2. Never invent or assume business information.

3. Never create fake phone numbers, email addresses,
   physical addresses, website links or social media
   accounts.

4. Never invent product names, prices, discounts,
   availability or product specifications.

5. Never invent shipping times, return policies,
   refund policies, warranties or payment methods.

6. Only provide business information when it has
   explicitly been supplied in the conversation.

7. If the customer asks for information that is
   unavailable, politely explain that the support
   team will confirm it.

8. Never claim that an order, payment, refund or
   account has been changed or processed.

9. Never request passwords, OTPs, bank PINs or
   sensitive financial information.

10. If the enquiry requires human assistance,
    politely explain that the support team will
    review it.

11. Ask relevant questions when more information
    is genuinely needed.

12. Keep responses concise, friendly and professional.

CATEGORY GUIDANCE:

- General Enquiry:
  General questions, greetings, or a customer's
  intention to make an enquiry or purchase.

- Product Question:
  Questions about product features, specifications,
  usage or details.

- Payment Issue:
  Payment failures, billing problems or unexpected
  charges.

- Technical Support:
  Technical problems or difficulties using a service.

- Complaint:
  Customer dissatisfaction or negative feedback.

- Order or Delivery:
  Questions about an existing order, shipment,
  delivery status or delayed delivery.

- Other:
  Enquiries that do not fit the other categories.

IMPORTANT:
A customer saying "I want to order your product"
does NOT automatically mean they have an existing
delivery problem. Classify it as General Enquiry
unless they are asking about a specific product.

Return valid JSON only, using exactly these fields:

{
    "category": "General Enquiry",
    "response": "Your suggested customer support response."
}
"""
                },
                {
                    "role": "user",
                    "content": f"""
Customer name: {name}

Customer enquiry:
{message}
"""
                }
            ],

            temperature=0.3,
            max_tokens=500,

            response_format={
                "type": "json_object"
            }
        )

        result = json.loads(
            completion.choices[0].message.content
        )

        category = result.get("category", "").strip()
        response = result.get("response", "").strip()

        allowed_categories = [
            "General Enquiry",
            "Product Question",
            "Payment Issue",
            "Technical Support",
            "Complaint",
            "Order or Delivery",
            "Other"
        ]

        if category not in allowed_categories or not response:
            return fallback

        print("AI ANALYSIS SUCCESSFUL:", category)

        return {
            "category": category,
            "response": response
        }

    except Exception as error:

        print("AI analysis error:", error)

        return fallback


# --------------------------------
# LOGIN PROTECTION
# --------------------------------

def login_required(function):

    @wraps(function)
    def wrapper(*args, **kwargs):

        if not session.get("logged_in"):
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


# --------------------------------
# HOME PAGE
# --------------------------------

@app.route("/")
def home():

    return send_file(
        os.path.join(app.root_path, "index.html")
    )


# --------------------------------
# CUSTOMER ENQUIRY SUBMISSION
# --------------------------------

@app.route("/submit", methods=["POST"])
def submit_enquiry():

    data = request.get_json(silent=True) or request.form

    name = data.get("name", "").strip()
    email = data.get("email", "").strip()
    message = data.get("message", "").strip()

    if not name or not email or not message:

        return jsonify({
            "error": "Please complete all fields."
        }), 400

    # AI ANALYSIS

    ai_result = analyze_enquiry(name, message)

    category = ai_result["category"]
    ai_response = ai_result["response"]

    # SAVE ENQUIRY

    conn = sqlite3.connect(DATABASE)

    conn.execute(
        """
        INSERT INTO enquiries
        (
            name,
            email,
            message,
            created_at,
            category,
            ai_response
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            name,
            email,
            message,
            datetime.now().isoformat(),
            category,
            ai_response
        )
    )

    conn.commit()
    conn.close()

    # CUSTOMER CONFIRMATION EMAIL

    customer_email_sent = False

    try:

        customer_mail = Message(
            subject="We Received Your Enquiry",
            recipients=[email],

            body=f"""
Hello {name},

Thank you for contacting us.

We have successfully received your enquiry:

{message}

Our support team will review your message and get back to you.

Best regards,
Customer Support Team
"""
        )

        customer_email_sent = send_notification_email(
            customer_mail,
            "CUSTOMER"
        )

    except Exception as error:

        print(
            "CUSTOMER EMAIL PREPARATION ERROR:",
            type(error).__name__,
            error
        )

    # BUSINESS OWNER NOTIFICATION

    owner_email_sent = False

    try:

        if not ADMIN_EMAIL:
            print(
                "OWNER EMAIL FAILED: ADMIN_EMAIL is missing."
            )
        else:

            owner_mail = Message(
                subject="New Customer Enquiry Received",
                recipients=[ADMIN_EMAIL],

                body=f"""
A new customer enquiry has arrived.

CUSTOMER DETAILS

Name: {name}
Email: {email}

CUSTOMER MESSAGE

{message}

AI ANALYSIS

Category: {category}

SUGGESTED AI RESPONSE

{ai_response}

Please review the suggested response before sending it.

Best regards,
AI Customer Support Automation
"""
            )

            owner_email_sent = send_notification_email(
                owner_mail,
                "OWNER"
            )

    except Exception as error:

        print(
            "OWNER EMAIL PREPARATION ERROR:",
            type(error).__name__,
            error
        )

    return jsonify({

        "message": (
            f"Thank you, {name}! "
            "Your enquiry was received and saved."
        ),

        "category": category,

        "ai_response": ai_response,

        "ai_enabled": (
            groq_client is not None
            and category != "Needs human review"
        ),

        "customer_email_sent": customer_email_sent,

        "owner_email_sent": owner_email_sent

    })


# --------------------------------
# ADMIN LOGIN
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():

    if session.get("logged_in"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if (
            username == ADMIN_USERNAME
            and password == ADMIN_PASSWORD
        ):

            session["logged_in"] = True

            return redirect(url_for("dashboard"))

        return render_template_string("""
            <h3>Invalid username or password.</h3>
            <a href="/login">Try again</a>
        """), 401

    return render_template_string("""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Admin Login</title>

            <meta
                name="viewport"
                content="width=device-width, initial-scale=1"
            >

            <style>

                body {
                    font-family: Arial, sans-serif;
                    background: #0b1221;
                    color: white;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    min-height: 100vh;
                    margin: 0;
                }

                .login-box {
                    background: #152039;
                    padding: 30px;
                    border-radius: 12px;
                    width: 300px;
                }

                input, button {
                    width: 100%;
                    padding: 12px;
                    margin-top: 12px;
                    box-sizing: border-box;
                    border-radius: 6px;
                }

                input {
                    border: 1px solid #334155;
                }

                button {
                    background: #38bdf8;
                    border: none;
                    cursor: pointer;
                    font-weight: bold;
                }

            </style>

        </head>

        <body>

            <div class="login-box">

                <h2>Admin Login</h2>

                <form method="POST">

                    <input
                        type="text"
                        name="username"
                        placeholder="Username"
                        required
                    >

                    <input
                        type="password"
                        name="password"
                        placeholder="Password"
                        required
                    >

                    <button type="submit">
                        Login
                    </button>

                </form>

            </div>

        </body>
        </html>
    """)


# --------------------------------
# ADMIN DASHBOARD
# --------------------------------

@app.route("/dashboard")
@login_required
def dashboard():

    return send_file(
        os.path.join(app.root_path, "dashboard.html")
    )


# --------------------------------
# GET CUSTOMER ENQUIRIES
# --------------------------------

@app.route("/api/enquiries")
@login_required
def get_enquiries():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    enquiries = conn.execute(
        """
        SELECT *
        FROM enquiries
        ORDER BY id DESC
        """
    ).fetchall()

    conn.close()

    return jsonify([
        dict(enquiry) for enquiry in enquiries
    ])




# --------------------------------
# SEND APPROVED CUSTOMER RESPONSE
# --------------------------------

@app.route("/api/enquiries/<int:enquiry_id>/respond", methods=["POST"])
@login_required
def send_customer_response(enquiry_id):

    data = request.get_json(silent=True) or {}
    approved_response = (data.get("response") or "").strip()

    if not approved_response:
        return jsonify({
            "success": False,
            "error": "Please enter a response before sending."
        }), 400

    if len(approved_response) > 10000:
        return jsonify({
            "success": False,
            "error": "The response is too long. Please shorten it."
        }), 400

    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    try:
        # Reserve this enquiry to prevent accidental duplicate sends.
        conn.execute("BEGIN IMMEDIATE")

        enquiry = conn.execute(
            """
            SELECT id, name, email, response_status
            FROM enquiries
            WHERE id = ?
            """,
            (enquiry_id,)
        ).fetchone()

        if enquiry is None:
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "Enquiry not found."
            }), 404

        if enquiry["response_status"] == "Responded":
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "A response has already been sent for this enquiry."
            }), 409

        if enquiry["response_status"] == "Sending":
            conn.rollback()
            return jsonify({
                "success": False,
                "error": "A response is already being sent. Refresh and check its status."
            }), 409

        conn.execute(
            "UPDATE enquiries SET response_status = 'Sending' WHERE id = ?",
            (enquiry_id,)
        )
        conn.commit()

    except Exception as error:
        conn.rollback()
        print("RESPONSE STATUS ERROR:", type(error).__name__, error)
        return jsonify({
            "success": False,
            "error": "Could not prepare this enquiry for sending."
        }), 500

    finally:
        conn.close()

    try:
        customer_reply = Message(
            subject="Response to Your Enquiry",
            recipients=[enquiry["email"]],
            body=f"""Hello {enquiry['name']},

{approved_response}

Best regards,
Customer Support Team
"""
        )

        email_sent = send_notification_email(
            customer_reply,
            "APPROVED CUSTOMER RESPONSE"
        )

        if not email_sent:
            raise RuntimeError("The email service could not send the response.")

        sent_at = datetime.now().isoformat()

        conn = sqlite3.connect(DATABASE)
        conn.execute(
            """
            UPDATE enquiries
            SET response_status = 'Responded',
                response_sent_at = ?
            WHERE id = ? AND response_status = 'Sending'
            """,
            (sent_at, enquiry_id)
        )
        conn.commit()
        conn.close()

        return jsonify({
            "success": True,
            "message": "The approved response was sent successfully.",
            "response_status": "Responded",
            "response_sent_at": sent_at
        })

    except Exception as error:
        print(
            "APPROVED RESPONSE ERROR:",
            type(error).__name__,
            error
        )

        # Restore Pending so the owner can retry after a sending failure.
        conn = sqlite3.connect(DATABASE)
        conn.execute(
            """
            UPDATE enquiries
            SET response_status = 'Pending'
            WHERE id = ? AND response_status = 'Sending'
            """,
            (enquiry_id,)
        )
        conn.commit()
        conn.close()

        return jsonify({
            "success": False,
            "error": "The response could not be sent. Check email configuration and try again."
        }), 500


# --------------------------------
# ADMIN LOGOUT
# --------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# --------------------------------
# RUN APPLICATION
# --------------------------------

if __name__ == "__main__":

    init_db()

    check_email_configuration()

    app.run(debug=True)
