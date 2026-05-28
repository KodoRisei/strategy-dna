"""Export FastAPI OpenAPI schema to JSON for frontend TypeScript codegen."""
import json
import sys

sys.path.insert(0, "/app")

from app.main import app

schema = app.openapi()
print(json.dumps(schema, indent=2))
