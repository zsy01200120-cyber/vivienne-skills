# Technology Packaging

Use this visual system as a starting point, then adapt the information design to the current transcript.

## Frame and palette

- Canvas example: 1280 x 720.
- Place the source video around 1160 x 632 with roughly 44-60 px outer margins.
- Background: `#05060A`.
- Cyan: `#69EAFF`; blue: `#3AA7FF`; violet: `#9B6CFF`.
- Magenta: `#FF4FD8`; alert red: `#FF5364`; white: `#F7FBFF`.
- Use a thin cyan glow frame, a slow grid or hexadecimal drift, and dark translucent information panels.

The frame should support the speaker rather than compete with them. Keep the face, mouth, hands, important products, and lower subtitle zone clear. Place panels in unused negative space and move them when the speaker or camera framing changes.

## Motion vocabulary

Prefer short, purposeful motion tied to speech:

- Scan or mask reveals for a new claim.
- Number counters for measured results that are actually spoken.
- Targeting brackets for a visual-center example.
- Progress lines or status markers for ordered steps.
- Quick emphasis pulses for a keyword, then return to a quiet state.

Use deterministic animation based on `useCurrentFrame()`. Avoid random values during render. Keep ambient motion slow and reserve faster motion for scene changes or spoken emphasis.

## Scene design

Split the transcript into semantic beats rather than fixed time intervals. Common beats include a problem hook, proof or result, principles, a concrete example, and a closing action. These are options, not required sections.

For each beat, extract only the words, numbers, or comparison needed on screen. Do not turn full captions into large motion-graphic text. Captions remain a separate delivery layer in Jianying.

Use the packaged `TechFrame` as the global wrapper. Put task-specific overlays in scene components. For an existing Remotion project, follow its composition registration, media, and rendering conventions.

## Visual review

Render stills from the opening, each major content beat, and the ending. Check:

- Text fits without clipping or unintended wrapping.
- Information remains readable over the video.
- The speaker and gestures stay visible.
- The lower caption-safe area remains clear.
- No overlay appears before its supporting speech or lingers into the next point.
- The final frame is intentional and not an accidental transition state.
