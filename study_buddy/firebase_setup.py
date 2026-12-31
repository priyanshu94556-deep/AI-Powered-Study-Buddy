"""
Firebase detection and clients.

Firebase is used only when .streamlit/secrets.toml contains both
[firebase] (web config, for Auth via pyrebase4) and
[firebase_service_account] (for Firestore via firebase-admin).
Otherwise the app falls back to the local SQLite database so it
still runs with working Login / Sign Up.
"""

_firestore_client = None
_pyrebase_auth = None


def _secrets():
    try:
        import streamlit as st

        return st.secrets
    except Exception:
        return None


def is_firebase_configured() -> bool:
    secrets = _secrets()
    if secrets is None:
        return False
    try:
        return "firebase" in secrets and "firebase_service_account" in secrets
    except Exception:
        return False


def _plain(value):
    """Convert Streamlit AttrDict secrets into plain dicts."""
    if hasattr(value, "items"):
        return {k: _plain(v) for k, v in value.items()}
    return value


def get_pyrebase_auth():
    global _pyrebase_auth
    if _pyrebase_auth is None:
        import pyrebase

        config = _plain(_secrets()["firebase"])
        _pyrebase_auth = pyrebase.initialize_app(config).auth()
    return _pyrebase_auth


def get_firestore():
    global _firestore_client
    if _firestore_client is None:
        import firebase_admin
        from firebase_admin import credentials, firestore

        if not firebase_admin._apps:
            service_account = _plain(_secrets()["firebase_service_account"])
            firebase_admin.initialize_app(credentials.Certificate(service_account))
        _firestore_client = firestore.client()
    return _firestore_client
