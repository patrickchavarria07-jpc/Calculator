"""Versioned local tape files. Loading validates and recalculates every entry."""

import json
import os
import tempfile

from calculator_model import TAPE_LIMIT, make_tape_entry

VERSION = 1
MAX_FILE_SIZE = 5_000_000
FIELDS = ("left", "operator", "right", "note", "left_approximate", "right_approximate")


def validate_entries(entries):
    if not isinstance(entries, list) or len(entries) > TAPE_LIMIT:
        raise ValueError("Invalid tape or too many entries")
    validated = []
    for item in entries:
        if not isinstance(item, dict) or any(field not in item for field in FIELDS):
            raise ValueError("Invalid tape entry")
        try:
            validated.append(make_tape_entry(*(item[field] for field in FIELDS)))
        except (ValueError, ArithmeticError, TypeError) as error:
            raise ValueError(f"Invalid tape entry: {error}") from error
    return validated


def save_tape(path, entries):
    validated = validate_entries(entries)
    payload = {"version": VERSION, "entries": [
        {field: entry[field] for field in FIELDS} for entry in validated
    ]}
    data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    if len(data) > MAX_FILE_SIZE:
        raise ValueError("Tape file is too large")
    directory = os.path.dirname(os.path.abspath(path))
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", dir=directory, delete=False) as file:
            temp_path = file.name
            file.write(data)
        os.replace(temp_path, path)
        temp_path = None
    finally:
        if temp_path is not None:
            os.unlink(temp_path)


def load_tape(path):
    with open(path, "rb") as file:
        data = file.read(MAX_FILE_SIZE + 1)
    if len(data) > MAX_FILE_SIZE:
        raise ValueError("Tape file is too large")
    try:
        payload = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise ValueError("Invalid tape file") from error
    if not isinstance(payload, dict) or type(payload.get("version")) is not int or payload["version"] != VERSION:
        raise ValueError("Unsupported tape file version")
    return validate_entries(payload.get("entries"))
