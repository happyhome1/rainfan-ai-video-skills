# Seedance 2.5 parameters and operating limits

Source basis: official Jimeng Seedance 2.5 user guide, document revision 8718, retrieved 2026-08-09.

## Input limits

| Input | Limit |
|---|---|
| Images | Up to 30. Each under 30 MB. jpeg, png, webp, bmp, tiff, gif, heic, heif. Aspect ratio 0.4–2.5. Width and height 300–6000 px. |
| Videos | Up to 10; combined duration no more than 30 s. Each 2–30 s, with practical tolerance about 1.8–30.2 s. mp4 or mov. 480p–4K. 24–60 FPS. Each under 200 MB. |
| Audio | Up to 10; combined duration no more than 30 s. Each 2–30 s, with practical tolerance about 1.8–30.2 s. wav or mp3. Each under 15 MB. |
| Audio-only reference | Supported. |

## Output and modes

- Standard duration: `-1` or 4–30 s, approximately 97–721 frames.
- Standard resolution options in the source guide: 480p and 720p.
- Ultra-long video mode: 30–180 s in one generation.
- Video extension: source video must be 30 s or shorter; one extension can add 4–30 s; a 30 s source plus 30 s extension can produce 60 s.
- Modes named in the source interface: all-purpose reference, smart editing, ultra-long video, first/last frame.

## Stability guidance

- Prefer 1–5 subjects for subject audio/video references. Six to ten may be less stable.
- Prefer subject clips of 5–10 s.
- Prefer 1–8 subjects in images. Nine to twelve may require more retries.
- Above five subjects, single-view identity images are usually steadier. If multiple views are necessary, use separate images rather than one crowded multi-view sheet.
- Prefer source videos under 20 s for editing.
- Prefer 1–5 reference images for video edits. Six to eight may be less stable.

Do not equate a platform maximum with a recommended input. Reduce subjects, reference count, duration, simultaneous edits, and camera complexity when reliability matters.

## Multimodal capabilities in the source guide

- voice/timbre reference;
- multi-person reference;
- audio-only drive;
- remove or separate BGM while retaining speech;
- local removal or editing;
- camera/viewpoint modification with spatial extrapolation;
- green-screen editing;
- white-model control for blocking and camera paths;
- bridge two videos with a generated transition;
- multi-panel storyboard reference.

