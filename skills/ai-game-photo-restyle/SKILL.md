---
name: ai-game-photo-restyle
description: Turn object or toy photos into a consistent set of cute, softly faceted, moderately low-poly game-character or prop renders for Tripo.ai. Use for game-style front, side, and back reconstruction images matching the included penguin reference. For faithful photo background cleanup without stylization, use ai-game-photo-prep instead.
---

# Tripo game assets

Create reconstruction reference images in the visual style of the approved penguin renders bundled with this skill. These are raster concept renders for Tripo.ai, not an actual mesh, topology specification, or rigged game asset.

## Visual anchor

Before generating, inspect [the approved front](references/penguin/front.png) and the relevant [left](references/penguin/left.png), [back](references/penguin/back.png), and [right](references/penguin/right.png) views. Use these images as style references in generation, not just inspiration described in prose. All four PNGs are intentional, reusable style references.

Carry forward this look across different subjects:

- Cute, rounded, substantial forms with gentle visible planar facets. Moderately low-poly: the silhouette is pleasing and readable, not a handful of crude geometric blocks. Do not imply an exact triangle count from a raster render.
- Broad, softly shaded facets rather than outlines, wireframes, harsh triangular color patches, or an origami appearance.
- Matte surfaces with subtle fine material grain. Simplify busy fur, yarn loops, and fabric detail into quiet texture; avoid individual hairs and photorealistic fuzz. Preserve a plush feeling without recreating the camera photograph.
- Soft, even, neutral illumination; mild form shading, no dramatic rim light, colored light, ground plane, cast shadow, or environmental reflections. Small controlled highlights suit glossy eyes or comparable source details.
- Faithful subject proportions, silhouette, color blocks, recognizable markings, and attachments. Keep source colors rather than assigning every asset the penguin's gray/ivory/yellow palette. Avoid making all subjects into penguins, adding eyes to props, or forcing oversized heads onto unrelated objects.
- Preserve the source's character. Cuteness should come primarily from softened forms and clean materials, not invented expressions, accessories, clothing, or exaggerated anatomy.

The example penguin has a plump pear-shaped body, rounded head, short neck, gray forehead wedge and back, ivory face/belly, black button eyes, golden yellow feet and a small rounded beak. Its slightly fuller beak was specifically requested by the user. Carry that choice forward for this penguin, but do not automatically exaggerate features of other subjects.

## Inputs and view assignment

Inspect each source image before editing or sending it to an image tool. Decode HEIC/HEIF locally if needed, apply orientation, and strip source metadata from working copies. Leave originals intact. Follow applicable privacy and upload instructions before sending any image.

Use supplied photos for identity, proportions, markings, and unseen-side evidence. Identify views visually. Default to a four-image turnaround: `front.png`, `left.png`, `back.png`, `right.png`, unless the user asks for a narrower set. `left` means the subject faces image-left; `right` means it faces image-right. For non-directional props, establish a consistent front and document the side convention.

If photos do not show every side, distinguish observed detail from inferred detail. Proceed with conservative inference where reasonable for a stylized concept, but ask if a missing view conceals an identity-critical feature. Never present invented rear markings or hidden geometry as observed. Mention meaningful source clipping or uncertainty.

## Generate a coherent turnaround

Use the built-in image generation/editing tool. Follow the imagegen skill when available. If the built-in tool fails or is unavailable, report that limitation; do not silently switch to a paid API. Use one output image per view, not a four-panel sheet as the Tripo input.

1. Establish the new subject's front design first. Provide its photo as the identity reference and the bundled penguin front as a separate style-only reference. Explicitly label their roles. For this same penguin, the bundled renders are the approved design; use them directly as the design anchor.
2. Inspect the front for recognizable identity, restrained facets, correct materials, and appropriate feature sizes. Correct substantial departures before making the remaining views. Do not require an extra approval step unless the user asked for one or an important ambiguity requires their choice.
3. Generate each remaining view using the new front render as the definitive design reference plus the corresponding subject photo as the geometry reference. Include a relevant approved side render as a style reference when needed. Explicitly request the same character rotated, not a fresh interpretation.
4. Request straight-on orthographic views at a common camera height: front, 90-degree left profile, 180-degree back, 90-degree right profile. Avoid three-quarter views and photo perspective. Maintain the same neutral pose, scale, body proportions, eye and feature heights, color boundaries, flipper/limb placement, and material treatment.
5. Evaluate all views together. Pay particular attention to side-to-side body depth, beak or muzzle projection, foot size, tail size/height, and whether rear features agree with the profiles. Reuse a successful side render as an additional reference if the opposite side drifts. Do not mirror a source with meaningful asymmetry.

Independent image generations can drift; reference conditioning improves agreement but does not guarantee exact 3D consistency. Do not claim these images were rendered from one verified mesh.

## Prompt recipe

Adapt the subject description and camera instruction; keep the shared style language stable. Never pass unresolved placeholders to the tool.

> Use case: style-transfer. Create a faithful game-asset interpretation of the subject for Tripo.ai multi-view reconstruction. Image 1 is the subject identity and shape reference. Image 2 is the approved penguin style reference only: transfer its rendering style, not its anatomy, markings, or palette. Cute moderately low-poly 3D game asset render: rounded volumes with gentle visible planar facets, enough geometry for a pleasing silhouette, not extremely low poly. Matte softly textured surfaces with subtle fine material grain; simplify busy fabric or fur, no individual hairs or loops. Preserve the subject's distinctive proportions, silhouette, colors, markings and attachments: [specific observed features]. No invented accessories, expressions or extra anatomy. [Requested view] strict orthographic view at body midheight. Neutral standing/resting pose. Soft neutral even lighting, no ground plane or cast shadow. Genuinely transparent background. Single full object centered on a square canvas with approximately 8% clear margin. Output 1024 by 1024 RGBA PNG. No text or watermark.

For subsequent views, replace the image-role clause:

> Image 1 is the definitive front design of this new asset: rotate this exact character/object, preserving its geometry, proportions, colors, facets and materials. Image 2 is the corresponding source photo, for silhouette and real details only; do not restore photographic texture. [Additional references and their roles, if used.] Render [specific view and direction], not a three-quarter view. [Observed view-specific features and what must be hidden from this angle.]

## Export and verify

Save a complete set under `tripo-game/` inside the user's source folder. Use `tripo-game-v2/`, etc. if that destination exists, unless replacement was requested. Keep source photos and earlier sets intact.

- Export 1024 x 1024, 8-bit RGBA PNGs with genuine alpha, not a painted checkerboard or solid background. This is the workflow's default size, not a claim about current Tripo upload limits.
- Use high-quality local resizing and transparent padding as needed. Preserve aspect ratios; never stretch a view. Standardize visible object height around 860 pixels on the 1024 canvas and center it with about 82 pixels above/below. Inspect alpha bounds for stray transparent-edge artifacts that could distort framing.
- Remove metadata and use lossless PNG optimization. These simplified renders may be well below 1 MB; do not inflate them to meet an arbitrary size target.
- Inspect every finished file and a temporary contact sheet on a neutral background. Verify dimensions, format, alpha, names, whole silhouettes, clean edges, consistent framing, and cross-view design agreement. Keep contact sheets outside the upload set.
- Make targeted image-tool corrections for substantive defects and recheck. Stop after two correction attempts per view and report any remaining limitation.

Report the output folder, four filenames or the requested subset, dimensions, transparency, approximate sizes, the side naming convention, and any unresolved inconsistencies. Briefly identify the built-in editing method and style prompt used. Preparing these images does not authorize uploading them to Tripo.ai, starting a reconstruction job, or claiming a finished game-ready model.
