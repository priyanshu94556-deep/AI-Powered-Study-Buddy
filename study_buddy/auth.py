"""
Authentication: Firebase Auth when configured, otherwise local accounts.
"""

from study_buddy import local_db
from study_buddy.firebase_setup import get_pyrebase_auth, is_firebase_configured


def _firebase_error(exc: Exception) -> RuntimeError:
    text = str(exc)
    if "EMAIL_EXISTS" in text:
        return RuntimeError("An account with this email already exists. Please sign in instead.")
    if "INVALID_PASSWORD" in text or "INVALID_LOGIN_CREDENTIALS" in text:
        return RuntimeError("Incorrect email or password. Please try again.")
    if "EMAIL_NOT_FOUND" in text:
        return RuntimeError("No account found with this email. Please sign up first.")
    if "WEAK_PASSWORD" in text:
        return RuntimeError("Password is too weak. Use at least 6 characters.")
    if "INVALID_EMAIL" in text:
        return RuntimeError("That email address does not look valid.")
    return RuntimeError("Authentication failed. Please check your details and try again.")


def sign_in(email: str, password: str) -> dict:
    email = email.strip().lower()
    if is_firebase_configured():
        try:
            user = get_pyrebase_auth().sign_in_with_email_and_password(email, password)
        except Exception as exc:
            raise _firebase_error(exc)
        return {"uid": user["localId"], "email": user.get("email", email)}
    return local_db.verify_user(email, password)


def sign_up(email: str, password: str) -> dict:
    email = email.strip().lower()
    if len(password) < 6:
        raise RuntimeError("Password must be at least 6 characters.")
    if is_firebase_configured():
        try:
            user = get_pyrebase_auth().create_user_with_email_and_password(email, password)
        except Exception as exc:
            raise _firebase_error(exc)
        return {"uid": user["localId"], "email": user.get("email", email)}
    return local_db.create_user(email, password)


def send_password_reset(email: str) -> None:
    email = email.strip().lower()
    if is_firebase_configured():
        try:
            get_pyrebase_auth().send_password_reset_email(email)
        except Exception as exc:
            raise _firebase_error(exc)
        return
    raise RuntimeError(
        "Password reset by email needs Firebase. In local mode, sign in with the "
        "demo account from the README or create a new account."
    )
