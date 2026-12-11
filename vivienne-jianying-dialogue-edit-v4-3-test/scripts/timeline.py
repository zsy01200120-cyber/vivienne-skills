"""Strict, normal-speed single-source timeline. All times are integer microseconds."""
from fractions import Fraction


class GateError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def integer(value, name, minimum=0):
    if type(value) is not int or value < minimum:
        raise GateError('PLAN_INVALID', f'{name} must be an integer >= {minimum}')
    return value


def frame_at(us, fps):
    value = Fraction(us) * fps / 1000000
    return (value.numerator * 2 + value.denominator) // (2 * value.denominator)


class Timeline:
    def __init__(self, plan):
        if plan.get('version') != 1:
            raise GateError('PLAN_INVALID', 'Only plan version 1 is supported')
        self.fps = Fraction(integer(plan['fps']['num'], 'fps numerator', 1),
                            integer(plan['fps']['den'], 'fps denominator', 1))
        integer(plan['canvas']['width'], 'width', 1)
        integer(plan['canvas']['height'], 'height', 1)
        duration = integer(plan['source']['duration_us'], 'source duration', 1)
        self.clips = {}
        self.duration = 0
        previous_end = 0
        if not plan['clips']:
            raise GateError('PLAN_INVALID', 'No retained clips')
        for clip in plan['clips']:
            key = clip['id']
            start = integer(clip['in_us'], 'clip in')
            end = integer(clip['out_us'], 'clip out', 1)
            if not isinstance(key, str) or not key or key in self.clips or start < previous_end or end <= start or end > duration:
                raise GateError('PLAN_INVALID', 'Duplicate ID, reordered/overlapping source, or invalid source range')
            if clip.get('speed', 1) != 1:
                raise GateError('UNSUPPORTED_DRAFT', 'Speed changes require a separate adapter')
            self.clips[key] = {**clip, 'output_us': self.duration}
            self.duration += end - start
            previous_end = end

    def at(self, anchor, allow_end=False):
        clip = self.clips.get(anchor['clip_id'])
        source = integer(anchor['source_us'], 'anchor source')
        if clip is None or source < clip['in_us'] or source > clip['out_us'] or (source == clip['out_us'] and not allow_end):
            raise GateError('ANCHOR_REMOVED', f'Anchor {anchor} is outside its retained clip; reselect it explicitly')
        return clip['output_us'] + source - clip['in_us']

    def frame(self, anchor):
        return frame_at(self.at(anchor), self.fps)
