# Caption Review

Produce a reviewed caption timeline before creating the Jianying draft.

## Transcription

1. Extract a mono 16 kHz WAV from the source.
2. Run an initial multilingual Whisper transcription.
3. Run a stronger second pass with topic vocabulary when names, products, jargon, or numbers are uncertain. Prefer multilingual `small` or better when available.
4. Re-run ambiguous 3-8 second ranges without a prompt so an incorrect prompt cannot reinforce a guess.
5. Review the ending call to action separately; automatic transcription often loses the final short phrase.

Convert Traditional Chinese to Simplified Chinese when the requested deliverable is Simplified Chinese. Fix clear homophones, product terms, number formatting, and punctuation only when supported by the audio and context. Do not silently rewrite the speaker's meaning.

## Segmentation

Aim for caption segments around 0.8-3 seconds. Avoid segments shorter than 0.35 seconds. Break at natural phrase boundaries and keep one readable thought per segment. Ensure segments are ordered, have positive duration, do not overlap, and do not extend beyond the rendered video.

Save UTF-8 JSON in this form:

```json
[
  {"start_ms": 0, "end_ms": 1600, "text": "第一句字幕"},
  {"start_ms": 1600, "end_ms": 3080, "text": "第二句字幕"}
]
```

Before delivery, compare the first, several middle, and final segments against the audio. Give special attention to the passages that required a second recognition pass.
