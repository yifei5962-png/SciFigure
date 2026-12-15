"""Read-only result preflight for SciFigure. Python 3.9+, standard library."""
import argparse
import json
import math
import re
import sys
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree as ET


def reject(token):
    raise ValueError('nonfinite number ' + token)


def finite(token):
    value = float(token)
    if not math.isfinite(value):
        reject(token)
    return value


def pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError('duplicate key ' + key)
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'), parse_constant=reject,
                      parse_float=finite, object_pairs_hook=pairs)


TYPES = {'object': (dict,), 'array': (list,), 'integer': (int,), 'number': (float, int),
         'string': (str,), 'boolean': (bool,), 'null': (type(None),)}
FORMATS = {'svg', 'png', 'pdf', 'eps', 'jpg', 'jpeg', 'tiff', 'tif', 'pptx', 'drawio',
           'ai', 'psd', 'csv', 'json', 'xlsx', 'xml', 'dot', 'md', 'py', 'txt', 'zip'}
COLLECTIONS = {'figures', 'artifacts', 'deliverables', 'output_files', 'exports'}
# These may legitimately point outside the output tree or contain quoted filenames.
METADATA = {'id', 'figure_id', 'name', 'title', 'caption', 'label', 'description',
            'format', 'formats_available', 'type', 'notes', 'status', 'alt', 'alt_text',
            'input', 'inputs', 'original', 'source', 'sources', 'source_file', 'source_path',
            'data_source', 'evidence', 'references', 'provenance', 'change_log', 'changes'}
PATH_KEYS = {'file', 'files', 'filename', 'filenames', 'path', 'paths', 'filepath', 'filepaths'}
FILE_HINTS = {'preview', 'previews', 'editable', 'editable_source', 'render', 'renders',
              'output', 'outputs', 'export', 'image', 'images'} | COLLECTIONS


def declared_artifacts(result, bad, review):
    """Discover named paths and format maps, ignoring source locators and prose."""
    def walk(value, location, active=False, mode=None):
        if isinstance(value, list):
            for i, item in enumerate(value):
                yield from walk(item, f'{location}[{i}]', active, mode)
        elif isinstance(value, dict):
            for key, item in value.items():
                name = re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', key).lower().replace('-', '_')
                if name in METADATA or name.startswith(('input_', 'original_', 'evidence_')):
                    continue
                here = active or name in COLLECTIONS
                field = None
                if here:
                    if name in PATH_KEYS or name.endswith(('_path', '_paths', '_file', '_files')):
                        field = 'path'
                    elif name in FORMATS or name.rsplit('_', 1)[-1] in FORMATS:
                        field = 'format'
                    elif name in FILE_HINTS:
                        field = 'hint'
                yield from walk(item, f'{location}.{key}', here, field)
        elif active:
            if not isinstance(value, str) or not value.strip():
                if mode == 'path':
                    bad.append('invalid artifact declaration ' + location)
                elif mode in ('format', 'hint') and not isinstance(value, bool):
                    review.append('check artifact declaration ' + location)
                return
            path = value.replace('\\', '/')
            if (mode in ('path', 'format') or PureWindowsPath(path).anchor
                    or '/' in path and mode == 'hint' or Path(path).suffix[1:].lower() in FORMATS):
                yield path
            elif mode == 'hint':
                review.append('check artifact declaration ' + location)
    yield from walk(result, '$')


def check_file(root, rel, bad, review):
    # Apply the same drive, root, UNC and separator policy on Linux and Windows.
    try:
        if PureWindowsPath(rel).anchor or ':' in rel or '\x00' in rel:
            raise ValueError('non-relative path')
        path = (root / rel).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file() or not path.stat().st_size:
            raise ValueError('outside output, missing or empty')
        ext = Path(rel).suffix.lower()
        if ext == '.svg':
            svg = ET.parse(path).getroot()
            if svg.tag.split('}')[-1] != 'svg':
                bad.append('invalid SVG root ' + rel)
            elif not svg.findall('.//{*}text'):
                review.append('check editable labels ' + rel)
        if ext in ('.pdf', '.png'):
            signature = {'.pdf': b'%PDF-', '.png': b'\x89PNG\r\n\x1a\n'}[ext]
            with path.open('rb') as stream:
                if not stream.read(8).startswith(signature):
                    bad.append('wrong file signature ' + rel)
    except (OSError, RuntimeError, ValueError, ET.ParseError, LookupError):
        bad.append('invalid artifact ' + rel)


def inspect(case, out, paths=()):
    c, result = read(case), read(out / 'result.json')
    bad, review = [], []
    if not isinstance(c, dict) or not isinstance(result, dict):
        raise ValueError('case and result must be objects')
    if ('case_id' not in c or 'case_id' not in result or result['case_id'] != c['case_id']
            or type(c['case_id']) is not type(result['case_id'])):
        bad.append('case_id mismatch')
    contract = c.get('output_contract')
    props = {}
    if isinstance(contract, dict) and ('properties' in contract or isinstance(contract.get('required'), list)
                                      or isinstance(contract.get('required_fields'), list)):
        props = contract.get('properties', {})
        if not isinstance(props, dict):
            props = {}
            review.append('inspect properties manually')
        required = contract.get('required', contract.get('required_fields', list(props)))
        if not isinstance(required, list) or not all(isinstance(k, str) for k in required):
            required = []
            review.append('inspect required fields manually')
    elif isinstance(contract, dict):
        required = list(contract)
        review.append('assumed flat contract; check key semantics')
    elif isinstance(contract, list) and all(isinstance(k, str) for k in contract):
        required = contract
    else:
        required = []
        review.append('unknown contract format')
    for key in required:
        if key not in result:
            bad.append('missing ' + key)
    for key, spec in props.items():
        if key not in result or not isinstance(spec, dict):
            continue
        kind = spec.get('type')
        if isinstance(kind, str) and kind in TYPES and type(result[key]) not in TYPES[kind]:
            bad.append('wrong type ' + key)
        if isinstance(spec.get('enum'), list) and result[key] not in spec['enum']:
            bad.append('invalid enum ' + key)
    files = [str(p).replace('\\', '/') for p in paths]
    files.extend(declared_artifacts(result, bad, review))
    files = list(dict.fromkeys(files))
    root = out.resolve()
    for rel in files:
        check_file(root, rel, bad, review)
    if not files:
        review.append('no artifact paths supplied or recognized')
    return {'errors': bad, 'manual': review, 'fields_checked': required, 'artifacts_checked': files,
            'scope': 'Top-level fields, recognized output declarations and listed files only. '
                     'Review other paths, nested constraints and scientific consistency separately.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('case', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('paths', nargs='*')
    args = parser.parse_args()
    try:
        report = inspect(args.case, args.out, args.paths)
    except (ValueError, OSError, RecursionError) as error:
        report = {'errors': [str(error)], 'manual': [], 'fields_checked': [], 'artifacts_checked': []}
    print(json.dumps(report))
    sys.exit(2 if report['errors'] else 0)
