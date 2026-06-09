"""
Application entry point.
Run with: python run.py
"""

import os
from app import create_app

app = create_app(os.environ.get("FLASK_ENV", "development"))

if __name__ == "__main__":
    print("\n  📚 BookVault API starting...")
    print("  ─────────────────────────────────")
    print("  URL     : http://127.0.0.1:5000")
    print("  Health  : http://127.0.0.1:5000/health")
    print("  API Key : dev-api-key-12345")
    print("  ─────────────────────────────────\n")
    app.run(host="0.0.0.0", port=5000, debug=True)
