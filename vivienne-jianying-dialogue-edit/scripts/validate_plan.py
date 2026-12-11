#!/usr/bin/env python3
"""Read-only checks for the normalized plan; never validates native Jianying or sound."""
import argparse
import json
import math
from fractions import Fraction
from pathlib import Path


def validate(plan, root):
    errors, warnings = [], []
    if not isinstance(plan, dict):
        return {'scope': 'plan_only', 'errors': ['plan must be an object'],
                'native_preview': 'unverified', 'audio_review': 'unverified'}
    report = {'scope': 'plan_only', 'errors': errors, 'warnings': warnings,
              'native_preview': 'unverified', 'audio_review': 'unverified'}

    def require(condition, message):
        if not condition:
            errors.append(message)

    def number(value):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError('expected finite number')
        return value

    def frame(value):
        number(value)
        if not isinstance(value, int) or value < 0:
            raise ValueError('expected nonnegative integer frame')
        return value

    def resource(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError('expected resource path')
        path = Path(value).expanduser()
        if not path.is_absolute():
            path = root / path
        require(path.is_file(), f'missing resource: {value}')

    def text(value):
        if not isinstance(value, str) or not value.strip():
            raise ValueError('expected nonempty text')
        return value

    try:
        require(plan['schema_version'] == 1, 'unsupported schema_version')
        fps_ratio = Fraction(str(plan['fps']))
        fps = float(fps_ratio)
        require(math.isfinite(fps) and fps > 0, 'fps must be positive')
        duration = frame(plan['duration_frames'])
        require(duration > 0, 'duration must be positive')
        if errors:
            return report
    except (KeyError, TypeError, ValueError, ZeroDivisionError, OverflowError) as exc:
        errors.append(f'plan header: {exc}')
        return report

    segments = plan.get('segments')
    events = plan.get('events')
    pauses = plan.get('pauses')
    if not all(isinstance(x, list) for x in (segments, events, pauses)):
        errors.append('segments, events and pauses must be arrays')
        return report
    require(bool(segments), 'empty segments')
    indexed, cursor = {}, 0
    for pos, segment in enumerate(segments):
        try:
            sid = text(segment['id'])
            require(sid not in indexed, f'duplicate segment: {sid}')
            resource(segment['source'])
            text(segment['text'])
            text(segment['speaker'])
            start, end = frame(segment['output_in_frame']), frame(segment['output_out_frame'])
            src_in, src_out = number(segment['source_in_seconds']), number(segment['source_out_seconds'])
            require(0 <= src_in < src_out, f'{sid}: invalid source interval')
            require(start == cursor, f'{sid}: timeline gap or overlap')
            require(start < end <= duration, f'{sid}: invalid output interval')
            require(abs((src_out - src_in) * fps - (end - start)) <= 1.001,
                    f'{sid}: source/output duration mismatch (only 1x speed supported)')
            if 0 < end - start and 3 * (end - start) < fps_ratio:
                warnings.append(
                    f'{sid}: short segment ({end - start} frames, output [{start}, {end}), '
                    f'source {src_in:.6f}–{src_out:.6f}s); review cut context before trimming'
                )
            indexed[sid] = segment
            cursor = end
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f'segment {pos + 1}: {exc}')
    require(cursor == duration, 'timeline end differs from duration_frames')

    seen, opening = set(), False
    for pos, event in enumerate(events):
        try:
            eid = text(event['id'])
            require(eid not in seen, f'duplicate event: {eid}')
            seen.add(eid)
            phrase = text(event['phrase'])
            for key in ('reason', 'semantic_group', 'evidence'):
                text(event[key])
            require(event['priority'] in ('primary', 'secondary'), f'{eid}: invalid priority')
            segment = indexed[event['segment_id']]
            target = frame(event['target_frame'])
            head = number(event['source_head_seconds'])
            require(segment['source_in_seconds'] <= head < segment['source_out_seconds'],
                    f'{eid}: source head outside segment')
            expected = segment['output_in_frame'] + (head - segment['source_in_seconds']) * fps
            require(abs(expected - target) <= 1.001, f'{eid}: source head mapping differs by >1 frame')
            require(segment['output_in_frame'] <= target < segment['output_out_frame'],
                    f'{eid}: target outside output segment')
            sub = event['subtitle']
            sub_start, sub_end = frame(sub['start_frame']), frame(sub['end_frame'])
            require(sub_start <= target < sub_end <= duration, f'{eid}: subtitle does not cover target')
            require(text(sub['yellow_text']) == phrase, f'{eid}: yellow phrase mismatch')
            require(abs(sub_start - target) <= 1, f'{eid}: yellow text onset differs by >1 frame')
            sound = event['sound']
            onset = None
            if sound is not None:
                resource(sound['file'])
                source_in = number(sound['source_in_seconds'])
                audible = number(sound['audible_onset_seconds'])
                timeline = number(sound['timeline_start_seconds'])
                number(sound['gain_db'])
                require(0 <= source_in <= audible and timeline >= 0, f'{eid}: invalid sound timing')
                onset = (timeline + audible - source_in) * fps
                require(0 <= onset < duration, f'{eid}: sound onset outside output')
                require(abs(onset - target) <= 1.001, f'{eid}: sound onset differs by >1 frame')
            animation = event['animation']
            if animation is not None:
                text(animation['name'])
                require(animation['yellow_only'] is True, f'{eid}: animation must affect yellow only')
                start = frame(animation['start_frame'])
                end = frame(animation['end_frame'])
                require(abs(start - target) <= 1, f'{eid}: animation onset differs by >1 frame')
                require(sub_start <= start < end < sub_end, f'{eid}: animation leaves no stable reading interval')
                require(sub_end - end >= math.ceil(0.4 * fps),
                        f'{eid}: animation stable reading interval below 0.4 seconds')
            zoom = event['zoom']
            if zoom is not None:
                mode = zoom['mode']
                require(mode in ('static', 'dynamic'), f'{eid}: invalid zoom mode')
                start, reset = frame(zoom['start_frame']), frame(zoom['reset_frame'])
                require(start == target, f'{eid}: zoom start differs from word head')
                require(start < reset <= duration, f'{eid}: invalid zoom interval')
                require(reset == frame(zoom['next_sentence_frame']), f'{eid}: reset differs from next full sentence')
                require(number(zoom['reset_scale']) == 1, f'{eid}: reset scale must be 1')
                scale = number(zoom['target_scale'])
                require(scale > 1, f'{eid}: target scale must exceed 1')
                if scale > 1.12:
                    warnings.append(f'{eid}: >112% requires composition review; historical 120% is not a default')
                if mode == 'dynamic':
                    require(number(zoom['start_scale']) == 1, f'{eid}: dynamic start scale must be 1')
                    reach = frame(zoom['reach_frame'])
                    require(reach == start + 2 and reach < reset, f'{eid}: dynamic zoom must reach in 2 frames before reset')
                else:
                    require(number(zoom['start_scale']) == scale, f'{eid}: static start must equal target scale')
            if onset is not None and 0 <= target < 3 * fps and 0 <= sub_start < 3 * fps and 0 <= onset < 3 * fps:
                opening = True
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f'event {pos + 1}: {exc}')
    require(opening, 'opening must include corresponding yellow phrase and sound onset within first 3 seconds')
    for pos, pause in enumerate(pauses):
        try:
            text(pause['id'])
            text(pause['evidence'])
            require(frame(pause['retained_frames']) in (2, 3), f'pause {pos + 1}: retained total must be 2-3 frames')
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(f'pause {pos + 1}: {exc}')
    if not pauses:
        warnings.append('No pause observations supplied; cut/pause review remains unverified')
    warnings.append('Checks trust entered timing and paths; inspect native draft and listen to verify actual output')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path, help='production-plan.json; relative media paths resolve beside this file')
    args = parser.parse_args()
    try:
        plan = json.loads(args.plan.read_text(encoding='utf-8'))
        report = validate(plan, args.plan.resolve().parent)
    except (OSError, ValueError, TypeError) as exc:
        report = {'scope': 'plan_only', 'errors': [str(exc)], 'native_preview': 'unverified', 'audio_review': 'unverified'}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report['errors'] else 0


if __name__ == '__main__':
    raise SystemExit(main())
