# POPLUARvids — Faceless 3D Documentary Production

## Canonical visual production system

All authored documentary scenes use the imported-asset, minimalist 3D documentary pipeline in tools/documentary_scene/. The visual direction uses broad characteristics of faceless 3D documentary channels such as Fern; it does not copy proprietary scene files, models, or exact shot designs.

### Character language
- Smooth, blank, expressionless human figures with no visible eyes, mouth or facial animation.
- Neutral white figures are the default; red and blue are reserved for meaningful character/story roles.
- Imported clothing and role-specific uniforms are preferred where a scene calls for them.
- Character movement must be readable and physically coherent: hands stay in front when reaching, contact is visible, grips align with the prop, and the object follows the hand during a lift.

### Environment language
- Primarily sparse, controlled interiors and built environments.
- Use externally published 3D rooms, offices, corridors, kitchens, cabinets, desks, chairs and practical props.
- Do not use forest, landscape, foliage, wildlife or generic nature scenes as the default visual environment.
- No procedural or AI-generated characters, props, furniture, room geometry, or textures. The renderer may assemble scenes, position imported objects, set cameras/lights, and animate imported rigs/props.
- Imported source assets must be CC0 or otherwise clearly licensed for the intended video use. Prefer full-quality assets with 2K or higher textures.

### Rendering standards
- Primary output: H.264 MP4, 1280x720, 24 fps.
- No captions, UI overlays, placeholder models, or unverified asset substitutions.
- A render is not approved until its MP4 passes technical validation and QA frames are visually checked.

## Current 5-second pipeline test

Run Actions -> Render imported-asset faceless documentary scene. The workflow downloads:
- Grab3D Home Office: full-quality CC0 model with 2K PBR textures and imported furniture.
- tevy Office Desk: CC0 desk set with separate practical objects, including a mug.
- KinemIQ / Quaternius humanoid animation archive: CC0 mannequin and motion clips, including a pick-up action.

The renderer fails closed if it cannot find a compatible rig, pick-up animation, or separate hand-sized prop. It does not silently replace missing elements with procedural assets.

## Legacy footage research

The sequential stock-footage download scripts and marine-footage manifests are retained as research/import utilities. They are not production renderers. All authored 3D documentary scenes use the imported-asset scene pipeline above.
