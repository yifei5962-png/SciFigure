"""Offline positive and negative tests. Run python -B scripts/regression.py."""
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET
import json
import subprocess
import sys

from contract import inspect
from figure import render, read, save, check, choose_font
from series import chart, check_chart
from verify import verify, direction

scripts = Path(__file__).resolve().parent
ex = scripts.parent / 'examples'


def rejects(fn, reason):
    try:
        fn()
    except ValueError as exc:
        check(reason in str(exc), f'expected {reason}, got {exc}')
    else:
        raise AssertionError('accepted invalid input: ' + reason)


def evidence_tests(t):
    net = t / 'net'
    check(render(ex / 'network.json', net) == 0, 'network failed')
    report = verify(net, ex)
    check(not report['errors'] and len(report['evidence']) == 15, report['errors'])
    check(read(net / 'audit.json')['rerouted'] == ['e4'], 'wrong bypass')
    lines = (ex / 'brief.txt').read_text(encoding='utf8').splitlines()
    edges = [line.split(' → ') for line in lines[7:]]
    arrows = ['→', '←', '->', '<-', '⟶', '⟵', '-->', '<--']

    def changed(values):
        (t / 'brief.txt').write_text('\n'.join(lines[:7] + values), encoding='utf-8-sig')
        return verify(net, t)

    for reverse in (False, True):
        values = []
        for arrow, (start, end) in zip(arrows, edges):
            if reverse != (arrow in ['←', '<-', '⟵', '<--']):
                start, end = end, start
            values.append(start + arrow + end)
        report = changed(values)
        expected = [f'reversed evidence e{i}' for i in range(8)] if reverse else []
        check(report['errors'] == expected, report['errors'])
        for i in range(8):
            check(report['evidence'][f'e{i}']['direction'] == ('reversed' if reverse else 'aligned'), i)
    patterns = ['{} ↔ {}', '{} <-> {}', '{} → C → {}', '{} ← C → {}',
                '{} 可导致 {}', '{} ⇌ {}', '不是 {} → {}', '{}（别名） -> {}']
    report = changed([s.format(*edge) for s, edge in zip(patterns, edges)])
    check(not report['errors'], report['errors'])
    check(len([msg for msg in report['manual'] if msg.startswith('manual direction')]) == 8, report)
    for kind, line, start, end in [('both', 'B → A', 'A', 'B'), ('associate', 'B → A', 'A', 'B'),
                                    ('flow', 'A A → B', 'A', 'B'), ('flow', 'A → A', 'A', 'A')]:
        check(direction(line, start, end, kind)[0] == 'manual', line)
    check(direction('AB → A', 'A', 'AB', 'flow')[0] == 'reversed', 'overlap')
    check('missing line e7' in changed(lines[7:-1])['errors'], 'missing source line')
    rejects(lambda: choose_font('DejaVu Sans', ['示例']), 'missing glyphs')
    rejects(lambda: choose_font('no-such-font.scifigure', ['A']), 'font unavailable')
    print('PASS network, provenance, 8 arrow forms in both directions, ambiguous evidence, missing fonts')


def contract_tests(t):
    out = t / 'net'
    case = t / 'case.json'
    result = out / 'result.json'
    save(case, {'case_id': 'T', 'output_contract': {
        'properties': {'case_id': {'type': 'string'}, 'figures': {'type': 'array'}},
        'required': ['case_id', 'figures']}})
    (out / '中文').mkdir()
    (out / '中文/图 1.svg').write_bytes((out / 'figure.svg').read_bytes())
    item = {'id': 'fig03', 'caption': '见 original.svg', 'source': {'file': '../input/paper.pdf'},
            'editable': True, 'editablePath': r'中文\图 1.svg',
            'previews': [{'path': 'figure.pdf'}, {'formats': {'png': 'figure.png'}}]}
    save(result, {'case_id': 'T', 'figures': [item, 'figure.svg']})
    for extra in ([], ['figure.svg']):
        report = inspect(case, out, extra)
        check(not report['errors'] and not report['manual'], report)
        check(set(report['artifacts_checked']) == {'中文/图 1.svg', 'figure.pdf', 'figure.png', 'figure.svg'}, report)
    (out / 'empty.pdf').write_bytes(b'')
    (out / 'broken.png').write_bytes(b'not PNG')
    (out / 'invalid.svg').write_bytes(b'<svg>')
    for obj in ['missing.svg', {'path': 'empty.pdf'}, {'files': ['../case.json']},
                {'previews': [{'png': 'broken.png'}]}, {'figurePath': 'invalid.svg'},
                {'path': r'..\case.json'}, {'exports': {'version': {'pdf': '/tmp/missing.pdf'}}},
                {'file': r'C:\unknown\bad.svg'}, {'file': r'\\server\share\bad.svg'},
                {'path': 'C:bad.svg'}, {'path': ''}, {'path': 42}]:
        save(result, {'case_id': 'T', 'figures': [obj]})
        check(inspect(case, out, ['figure.svg'])['errors'], 'invalid declaration accepted ' + str(obj))
    save(result, {'case_id': 'T', 'figures': [], 'deliverables': {'nested': {'figures': ['absent.pdf']}}})
    check('invalid artifact absent.pdf' in inspect(case, out)['errors'], 'nested figures')
    save(result, {'case_id': 'wrong', 'figures': 'figure.svg'})
    check(inspect(case, out)['errors'] == ['case_id mismatch', 'wrong type figures'], 'structure')
    for number in ('1e9999', '-1e9999', 'NaN', 'Infinity', '-Infinity', '1, "value": 2'):
        result.write_text('{"case_id":"T","figures":["figure.svg"],"meta":[{"value":' + number + '}]}',
                          encoding='utf8')
        reason = 'duplicate key' if ',' in number else 'nonfinite number'
        rejects(lambda: inspect(case, out), reason)
        run = subprocess.run([sys.executable, '-B', scripts / 'contract.py', case, out],
                             capture_output=True, check=False)
        check(run.returncode == 2 and reason in json.loads(run.stdout)['errors'][0], run)
    save(result, {'case_id': 'T', 'figures': ['figure.svg'], 'meta': [1e308, '1e9999']})
    check(not inspect(case, out)['errors'], 'finite number or quoted text rejected')
    print('PASS nested file declarations, CLI union, Windows/POSIX paths, signatures, schema, JSON numbers')


def edit_tests(t):
    check(render(ex / 'demo.json', t / 'old') == 0, 'demo')
    check(render(t / 'old/model.json', t / 'new', ex / 'edit.json') == 0, 'edit')
    result = verify(t / 'new', None, t / 'old', ['d'])
    stats = result['measurements']
    check(not result['errors'] and stats['changed_box'] and stats['outside_box'] is None, result)
    check('unexpected pixel change' in verify(t / 'new', None, t / 'old', ['a'])['errors'], 'wrong allowed region')
    print('PASS edit scope and pixel delta')


def chart_tests(t):
    spec = ex / 'series.json'
    base = t / 'base'
    chart(spec, base)
    svg = base / 'figure.svg'
    original = svg.read_bytes()
    for selector, key, new, reason in [
        ("series-0", 'x', '999', 'SVG point displacement'),
        ("legend-mark-0", 'style', 'fill: #111111', 'legend color'),
        ("legend-mark-0", '{http://www.w3.org/1999/xlink}href', '#missing', 'broken marker'),
        ("legend-name-0", None, '改名', 'legend name'),
        ("axis-y", None, '电压 (V)', 'axis label')]:
        root = ET.fromstring(original)
        group = root.find(f".//*[@id='{selector}']")
        if key:
            group.find('.//{*}use').set(key, new)
        else:
            group.find('.//{*}text').text = new
        svg.write_bytes(ET.tostring(root, encoding='utf-8'))
        rejects(lambda: check_chart(spec, base), reason)
    svg.write_bytes(original)
    path = base / 'points.csv'
    s = path.read_text(encoding='utf8')
    path.write_text(s.replace(',78,', ',72,'), encoding='utf8')
    rejects(lambda: check_chart(spec, base), 'stale CSV')
    chart(base / 'series.json', t / 'mod')
    def pts(k):
        return read(t / k / 'mapping.json')['points']
    check([p['id'] for p, q in zip(pts('base'), pts('mod')) if p != q] == ['A2'], 'wrong point')
    for bad, reason in [(s.replace('ms,mV', 'ms,V', 1), 'unit/value'),
                        (s.replace(',78,', ',nan,'), 'unit/value'),
                        (s.replace(',78,', ',178,'), 'clipped point')]:
        path.write_text(bad, encoding='utf8')
        rejects(lambda: chart(base / 'series.json', t / 'bad'), reason)
    cfg = read(spec)
    cfg['mode'] = 'scatter'
    cfg['y'].update(scale='log', limits=[1, 100])
    cfg['x'].pop('limits')
    path.write_text(s, encoding='utf8')
    save(base / 'log.json', cfg)
    chart(base / 'log.json', t / 'log')
    check(r'\mathdefault' not in (t/'log/figure.svg').read_text(encoding='utf8'), 'literal math markup')
    print('PASS linear and log charts, coordinates, legend colors and labels, units, stale CSV, point change, limits')


if __name__ == '__main__':
    with TemporaryDirectory() as folder:
        for test in (evidence_tests, contract_tests, edit_tests, chart_tests):
            test(Path(folder))
