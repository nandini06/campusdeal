"""Export the canonical OpenAPI document for frontend type generation."""
import json

from backend.main import app

if __name__ == "__main__":
    print(json.dumps(app.openapi()))
