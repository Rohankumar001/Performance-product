import json
from pathlib import Path
import jsonschema

SCHEMA_PATH = Path(__file__).parent / "schema.json"


def validate_scenario(data: dict) -> tuple[bool, str | None]:
    """Validate scenario dict against schema.json.
    Returns (is_valid, error_message)."""
    with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
        schema = json.load(f)

    try:
        jsonschema.validate(instance=data, schema=schema)
        return True, None
    except jsonschema.ValidationError as err:
        return False, f"Validation error at {'/'.join(str(v) for v in err.path)}: {err.message}"
    except Exception as e:
        return False, str(e)

