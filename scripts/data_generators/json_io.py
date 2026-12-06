"""json_io.py - shared JSON reader/writer for the Sunreach data generators.

The collection files can be saved by different tools (Compass exports, editors
on Windows, previous generator runs), so they may carry a UTF-8 BOM, a UTF-16
BOM or CRLF endings. This reader tolerates all of those and FAILS LOUDLY
otherwise.
"""
import json
import os


def _parse_float(text):
    # JSON.parse('1.0') is the number 1, which JSON.stringify prints as `1`.
    value = float(text)
    return int(value) if value.is_integer() and abs(value) < 1e21 else value


def _reject_constant(name):
    raise ValueError(f'Unexpected token {name} in JSON')


def parse_json(text):
    return json.loads(text, parse_float=_parse_float, parse_constant=_reject_constant)


def read_json(file_path):
    resolved = os.path.abspath(os.path.join(os.getcwd(), file_path))
    try:
        with open(resolved, 'rb') as fh:
            data = fh.read()
    except OSError as error:
        raise RuntimeError(
            f'Cannot read "{file_path}" (resolved to {resolved}): {error}'
        ) from error

    is_utf16_le = len(data) >= 2 and data[0] == 0xFF and data[1] == 0xFE
    if is_utf16_le:
        text = data[: len(data) // 2 * 2].decode('utf-16-le', errors='replace')
    else:
        text = data.decode('utf-8', errors='replace')
    if text.startswith('\ufeff'):
        text = text[1:]

    try:
        return parse_json(text)
    except ValueError as error:
        raise RuntimeError(f'"{file_path}" is not valid JSON: {error}') from error


def read_collection(file_path):
    """Reads a collection file and checks it is a non-empty array."""
    data = read_json(file_path)
    if not isinstance(data, list) or len(data) == 0:
        raise RuntimeError(f'"{file_path}" must contain a non-empty JSON array.')
    return data


def dumps(data, indent=2):
    """JSON.stringify(data, null, indent)."""
    return json.dumps(data, ensure_ascii=False, indent=indent)


def dumps_compact(data):
    """JSON.stringify(data)."""
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def write_text(file_path, text):
    with open(file_path, 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(text)


def write_json(file_path, data):
    """UTF-8 without BOM, LF endings, 2-space indentation, trailing newline."""
    write_text(os.path.abspath(os.path.join(os.getcwd(), file_path)), dumps(data) + '\n')
