---
name: ascii-3d
description: Build animated 3D ASCII scenes, screensavers, and model previews with surface-lit character shading in the Black Sun terminal style. Use for shaded three-dimensional character rendering and related koi or procedural geometry animations.
---

# Shaded ASCII 3D

Use the working [HTML starter](assets/starter.html) when creating a standalone preview. Copy it into the user's project and adapt the geometry and controls to the request. It runs offline with no dependencies. For an existing renderer, preserve its entry points and use these visual defaults where appropriate.

## Visual direction

The reference is the pale, densely shaded 3D terminal aesthetic of voxcii, https://github.com/ashish0kumar/voxcii. The bundled implementation is original procedural JavaScript, inspired by that rendering approach.

- Default background is dark blue-gray `#1e1e2e`, with neutral gray characters and a slight lavender tint.
- Use a fixed monospace grid, approximately 5 pixels wide by 9 pixels high per cell at the starter's display size. Preserve cell aspect when projecting geometry.
- Construct volumetric surfaces, estimate their normals, apply directional lighting plus low ambient light, and map brightness to a character ramp. Keep a depth buffer per cell so nearer geometry hides farther geometry.
- Character density should reveal volume. Keep the glyphs aligned to the screen grid as objects rotate. Map color independently when the user wants materials such as ivory, vermilion, and sumi koi markings.
- Prefer crisp glyphs, readable shading, quiet empty space, and smooth motion. Introduce glow, scanlines, noise, or outlines only when requested.

## Geometry and movement

The starter samples parametric surfaces into a cell depth buffer. This works for smooth procedural objects. For imported meshes, rasterize triangles with interpolated depth and normals, preserving the same lighting and glyph output.

Use surface sampling dense enough to avoid unintended holes. Estimate normals after deformation or transform normals consistently. Center and scale the object from its bounds, preserving proportions across viewport sizes.

Koi should have elongated bodies, tapered peduncles, forked tails, restrained fins, and a lateral wave increasing toward the tail. Keep the head stable. Use gentle steering with bounded angular acceleration and consistent physical speed across screen axes. The starter's circular paths are demonstration motion; use smooth wandering trajectories when requested.

## Delivery and verification

Provide the requested number of distinct scenes and an accessible way to preview them. Pause animation in hidden documents and avoid rendering off-screen previews. Keep integration into a live screensaver separate until the user requests it.

Check syntax and execute every scene at several animation times and viewport sizes. Inspect the actual browser output for silhouettes, occlusion, character density, clipping, and motion. Clearly report any visual verification that could not be completed. Avoid claiming an exact reference match from source inspection alone.
