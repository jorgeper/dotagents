---
name: ai-game-photo-prep
description: Prepare four photos of an object in a local folder for Tripo.ai by removing backgrounds, cropping, and exporting reasonably sized PNGs named front, left, back, and right. Accept HEIC and other common image formats.
---

# Tripo-ready photos

Given a local folder containing four object photos, create `tripo-ready/` inside that folder with `front.png`, `left.png`, `back.png`, and `right.png`.

## Inspect and identify views

- Inspect the folder's top-level images; exclude the output folder. Accept HEIC/HEIF, JPEG, PNG, WebP, TIFF, or other locally decodable formats. If there are not exactly four plausible source photos, ask which images to use rather than silently selecting unrelated files.
- Decode unsupported inspection formats locally to temporary PNGs, applying EXIF orientation. On macOS, `sips -s format png INPUT --out TEMP.png` can convert HEIC. Inspect every source before editing or sending it to an image tool. Do not carry location or other source metadata into outputs.
- Identify front, back, and the two side views visually, not from file order. By default, `left` means the subject faces image-left and `right` means it faces image-right, matching this user's naming convention. State that convention in the result; honor an explicitly requested anatomical or camera-side convention instead. Ask if the views cannot be assigned reliably.
- Note clipped parts or occlusions. Preserve what was actually photographed; do not invent missing geometry. Tell the user which view is incomplete and suggest a replacement photo when it matters for reconstruction, without blocking the other images.

## Background removal and framing

Use the built-in image generation/editing tool for background extraction, one edit per source. If the imagegen skill is available, follow its editing workflow. Inspect local edit targets with `view_image` before passing their paths. Request actual transparency, not a painted checkerboard or white background. If the editing tool is unavailable or fails, explain the limitation; do not silently switch to a paid API workflow.

Use this prompt, adapted only for the source view and any observed clipping:

> Use case: background-extraction. Edit target: this photo, [view] of the object. Remove all surroundings, supports that are not part of the object, other objects, and cast shadows to a genuinely transparent background. Preserve the photographed object: camera angle, silhouette, proportions, original lighting, materials, texture, colors, markings, scratches, and attached labels. Do not redraw, beautify, repair, rotate, mirror, change perspective, or invent missing parts. Crop excess empty space and center the visible object on a square canvas with approximately 8% clear margin around it. Output a 1024 by 1024 PNG for 3D reconstruction. No added text or watermark. [Describe any source clipping and require that it remain unfilled.]

Keep the same framing policy across all four views. Do not stretch objects or force different silhouettes to have the same width and height. Preserve full visible fins, handles, projections, and other fine features. Keep object surface details even when they look like dirt or defects; the request is background cleanup.

## Export and check

- Save finished files under the supplied folder's `tripo-ready/`, leaving the source files unchanged. If a target already exists, use a consistent version suffix for the new set unless replacement was explicitly requested.
- Deliver **1024 × 1024, 8-bit RGBA PNGs** with genuine alpha transparency. This is the user's default size, not a claim about Tripo's current upload limits. Downscale an oversized generated image using a high-quality local resampler while preserving alpha; do not stretch a nonsquare result.
- Aim for roughly **1–3 MB per image**. Use lossless PNG optimization and remove metadata if necessary. Avoid shipping full-resolution camera conversions or multi-megapixel generated originals. Do not sacrifice edge quality, subtle color, or texture just to meet a rigid byte target; report unusually large files.
- Visually inspect each finished view for background remnants, halos, chopped edges, altered geometry, changed markings, and correct naming. Confirm dimensions, PNG format, alpha, and file sizes. If a substantive defect remains, make a targeted correction and inspect again; stop after two correction attempts per view and report any unresolved limitation.
- Report the output folder, filenames, dimensions, approximate sizes, side naming convention, and any source clipping or unresolved defects. Mention that originals are preserved and briefly summarize the editing method and prompt used.

Preparing files does not authorize uploading them to Tripo.ai or submitting a reconstruction job.
