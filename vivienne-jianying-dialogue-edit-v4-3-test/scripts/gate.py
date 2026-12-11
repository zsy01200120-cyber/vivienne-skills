#!/usr/bin/env python3
"""Isolated test-job CLI. Reads draft; writes reports only. Does not install drafts."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from draft_gate import REVIEW_NAMES, digest, inspect, load, local_path


def safe_job(value):
    path = Path(value).absolute()
    if path.resolve() != path or not path.is_dir():
        raise ValueError('Job must be a real directory, not a symlink')
    marker = path / '.isolated-test-job'
    if marker.is_symlink() or not marker.is_file() or marker.read_text().strip() != 'v4.3-test':
        raise ValueError('Job requires an explicit .isolated-test-job marker containing v4.3-test')
    for name in ('qc-report.json', 'review-records.json', 'DELIVERY.md'):
        if (path / name).is_symlink():
            raise ValueError(f'Refusing symlink output: {name}')
    return path


def write(job, name, value):
    target = job / name
    if target.is_symlink() or target.resolve().parent != job:
        raise ValueError('Unsafe report path')
    # Replace a fresh temporary file, rather than writing through links/hardlinks.
    import os
    import tempfile
    fd, temp = tempfile.mkstemp(prefix='.gate-', dir=job)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            stream.write(value)
        os.replace(temp, target)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def write_json(job, name, value):
    write(job, name, json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['check', 'record-review', 'deliver'])
    parser.add_argument('--job', required=True)
    parser.add_argument('--require-reviewed', action='store_true')
    parser.add_argument('--check', choices=REVIEW_NAMES)
    parser.add_argument('--status', choices=['pass', 'fail'])
    parser.add_argument('--evidence')
    parser.add_argument('--reviewer')
    parser.add_argument('--note')
    parser.add_argument('--fingerprint')
    args = parser.parse_args(argv)
    try:
        job = safe_job(args.job)
        try:
            report = inspect(job)
        except (ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError, OSError) as exc:
            report = {'version': 1, 'fingerprint': 'invalid-input', 'decision': 'blocked',
                      'machine': {'status': 'fail', 'issues': [{'code': 'INPUT_INVALID', 'message': str(exc)}]},
                      'required_reviews': REVIEW_NAMES, 'reviews': {n: {'status': 'stale'} for n in REVIEW_NAMES}}
        write_json(job, 'qc-report.json', report)
        if (job / 'DELIVERY.md').exists():
            write(job, 'DELIVERY.md', '# 需按当前报告重新交付\n\n旧交付说明已撤销，不可作为已验收交付。\n当前状态：' + report['decision'] + '\n当前指纹：' + report['fingerprint'] + '\n')
        if args.command == 'record-review':
            if not all((args.check, args.status, args.evidence, args.reviewer and args.reviewer.strip(), args.note and args.note.strip(), args.fingerprint)):
                raise ValueError('Review needs check, status, evidence, reviewer, note and current fingerprint')
            if args.fingerprint != report['fingerprint']:
                raise ValueError('Review fingerprint is stale; inspect current draft before recording')
            if report['machine']['status'] != 'pass':
                raise ValueError('Repair structural errors before recording visual/listening review')
            evidence = local_path(job, args.evidence)
            if evidence.parent != job and job not in evidence.parents:
                raise ValueError('Copy review evidence into the isolated job first')
            record = {'check': args.check, 'status': args.status, 'fingerprint': report['fingerprint'],
                      'reviewer': args.reviewer.strip(), 'note': args.note.strip(),
                      'evidence': str(evidence.relative_to(job)), 'evidence_sha256': digest(evidence),
                      'recorded_at': datetime.now(timezone.utc).isoformat()}
            records = load(job / 'review-records.json') if (job / 'review-records.json').exists() else []
            records.append(record)
            write_json(job, 'review-records.json', records)
            report = inspect(job)
            write_json(job, 'qc-report.json', report)
        if args.command == 'deliver':
            if report['decision'] == 'blocked':
                raise ValueError('Delivery blocked; inspect qc-report.json')
            if args.require_reviewed and report['decision'] != 'reviewed-draft':
                print('Required visual/listening reviews are missing or stale', file=sys.stderr)
                return 3
            title = '已完成记录中验收的草稿' if report['decision'] == 'reviewed-draft' else '待视听验收草稿'
            lines = [f'# {title}', '', f'当前指纹：{report["fingerprint"]}', '',
                     '结构检查：通过（仅限报告声明的支持范围）。',
                     '检查器未操作剪映、未登记草稿、未播放视频；视听状态来自单独记录的证据。', '']
            lines += [f'- {n}: {report["reviews"][n]["status"]}' for n in report['required_reviews']]
            write(job, 'DELIVERY.md', '\n'.join(lines) + '\n')
        print(json.dumps({'decision': report['decision'], 'fingerprint': report['fingerprint'],
                          'errors': len(report['machine']['issues'])}, ensure_ascii=False))
        return 2 if report['decision'] == 'blocked' else 0
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
