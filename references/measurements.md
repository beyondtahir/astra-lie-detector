# Interpreting the timeline

Each row starts at an absolute time in seconds, sampled at 10 Hz. Report tenths of a second. A mixed soundtrack cannot establish which person made a sound. No image crops, speaker profiles, embeddings, audio or transcript are exported by the analyzer.

| Observation | How it is measured | What to check |
| --- | --- | --- |
| Face count | OpenCV frontal-face detections on a grayscale preview fitted into 384 × 384. Minimum face width 50 pixels. | Profiles, blur, other objects, glasses or shadows can confuse detection. A count of zero means no detection. |
| Upper and lower change | Align two successive single-face regions using sparse optical flow, a robust similarity transform and a median brightness adjustment. Average absolute pixel difference in fixed upper and lower regions, 0–255 grayscale levels. | Includes eyes or mouth area depending on framing. Does not measure blinks, gaze direction or lip shape. A hand or moving shadow can produce a peak. |
| Position shift | Displacement of aligned face center as a percentage of the preceding face width over 100 ms. | Inspect for camera movement or a cut. The first frame, poor correspondence and ambiguous faces have no value. |
| Audio level | RMS of mono 16 kHz samples in 100 ms windows, expressed as dBFS with a −100 dBFS floor. Near-limit flags indicate at least one sample at 99.9% of full scale. | Listen for clipping. One high sample alone cannot prove distortion. An absent signal is left blank. |
| Quiet intervals | At least 0.4 s at or below the 90th percentile level minus 24 dB, with threshold limited to −60 through −35 dBFS. | A gap might be intentional, an edit, a breath or a muted microphone. There is no automatic attribution. |
| Pitch | Normalized difference on overlapping 50 ms windows, 70–400 Hz. Median of periodic estimates per row. Quiet or uncertain rows have no estimate. | Music and periodic tones also register. Exclude background tracks before discussing a speaker’s vocal variation. |

Treat fewer than five pitch samples as insufficient for a pitch range. When fewer than half of adjacent frames align, restrict comments to specific valid pairs. With multiple faces or a shot change, avoid assuming continuity of identity. Large changes can break tracking. Compare across takes only with similar lighting, placement and microphone gain.

Review markers flag near-limit audio, a position shift of 5% of face width, lower-region change of at least 4 gray levels alongside periodic audio, a 10 dB rise to at least −35 dBFS or a pitch step of 3–9 semitones. The script prioritizes near-limit readings and overlapping observations and retains at most five, at least one second apart. These are editing heuristics. There is no human classification or overall score.

## Example feedback

“When the sound comes back at 4.2 s, check whether the first word feels rushed. Replay the preceding half-second. If the edit clips the start of the word, restore two or three frames.” Use this form only when the observations support it.
