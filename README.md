# AI Customer Support Automation

An AI-powered customer support system that helps businesses receive, organize, analyze, and respond to customer enquiries.

The application uses artificial intelligence to classify customer enquiries and generate suggested responses. A human administrator reviews and approves each response before it is emailed to the customer.

**Live Demo:** https://ai-customer-support-automation-jta0.onrender.com

**GitHub Repository:** https://github.com/jibreel-saeed/AI-Customer-Support-Automation

## Features

- **Customer Enquiry Form:** Customers can submit enquiries through a web interface.
- **AI-Powered Analysis:** Groq AI analyzes incoming enquiries and identifies their categories.
- **AI-Generated Responses:** Generates professional suggested replies.
- **Admin Dashboard:** Administrators can review and manage submitted enquiries.
- **Human Approval:** Responses must be reviewed and approved before sending.
- **Email Integration:** Resend API sends approved customer responses.
- **Database Storage:** Supabase PostgreSQL stores customer enquiries and response information.
- **Deployment:** Hosted online using Render.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| Groq AI | Enquiry analysis and response generation |
| PostgreSQL | Database |
| Supabase | Hosted database |
| Resend | Email delivery |
| HTML, CSS, JavaScript | Frontend |
| Render | Application hosting |
| Git & GitHub | Version control |

## How It Works

1. A customer submits an enquiry.
2. The application receives and stores the enquiry.
3. Groq AI analyzes the message.
4. The system generates a suggested response.
5. The administrator reviews the enquiry and suggested response.
6. The administrator approves and sends the response.
7. Resend delivers the approved email to the customer.

**Important:** AI-generated responses are not sent automatically. Human review and approval are part of the workflow.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/jibreel-saeed/AI-Customer-Support-Automation.git
cd AI-Customer-Support-Automation
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root and configure the required values:

```env
FLASK_SECRET_KEY=your_secret_key
ADMIN_USERNAME=your_admin_username
ADMIN_PASSWORD=your_admin_password

DATABASE_URL=your_supabase_database_url

GROQ_API_KEY=your_groq_api_key

RESEND_API_KEY=your_resend_api_key
RESEND_FROM_EMAIL=your_verified_sender
ADMIN_EMAIL=your_admin_email
```

Use your own credentials. Never publish your `.env` file or commit API keys, passwords, or database credentials to GitHub.

### 5. Run the application

```bash
python app.py
```

Open the local application:

```text
http://127.0.0.1:5000
```

## Deployment

The application is deployed using Render.

Deployment configuration:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn --workers 1 --threads 2 --timeout 120 app:app`

Configure the required environment variables in the Render dashboard.

For production email delivery to arbitrary customer addresses, configure and verify a sending domain with Resend.

## Security Considerations

- Keep API keys and database credentials in environment variables.
- Never commit `.env` files.
- Use a strong administrator password.
- Review AI-generated responses before sending them.
- Configure production security settings and access controls before handling real customer data.

## Future Improvements

- Customer enquiry analytics and reporting.
- More advanced enquiry categorization.
- Search and filtering in the admin dashboard.
- Multi-user administrator accounts and permissions.
- Additional customer communication channels.

## Author

**Jibreel Saeed Adam**

Computer Science Graduate | Web Developer | AI Automation Developer

GitHub: https://github.com/jibreel-saeed

LinkedIn: https://linkedin.com/in/jibrin-saeed-adam-797509210

---

Built to demonstrate practical AI integration, backend development, database management, email automation, and human-in-the-loop workflows.