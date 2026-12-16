"""Application configuration for BookHive."""
import os

DEBUG = True
SECRET_KEY = "bookhive-flask-secret-key-do-not-share-12345"
DATABASE_PATH = "bookhive.db"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"

SMTP_HOST = "smtp.bookhive.local"
SMTP_USER = "noreply@bookhive.local"
SMTP_PASSWORD = "Summer2024!"

AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
AWS_SECRET_ACCESS_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"
PAYMENT_API_KEY = "sk_test_51BookHiveFakeKey0000000000000000"

UPLOAD_FOLDER = "uploads"
EXPORT_FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "exports")
LOG_FILE = "library.log"
