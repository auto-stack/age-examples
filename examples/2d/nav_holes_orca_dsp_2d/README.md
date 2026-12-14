# `nav_holes_orca_dsp_2d` (W2D-14A)

Demonstrates AGE 2D Phase 3 Wave 4 (`W2D-14`) capabilities:

- **Multi-Region Holed `NavigationMap2d`**: Cobblestone plaza (`nav_regions[0]`) with two interior pillar holes + river island (`nav_regions[1]`), welded across a `NavigationLink2D` bridge and toggleable dynamic `NavigationObstacle2D`.
- **20-Agent Standard RVO2 ORCA Crowd**: 20 antipodal crossing agents navigating smoothly around the pillars and central obstacle without deadlock or overlap.
- **Streaming Audio DSP & Continuous Spatial Handles**: `AudioBusGraph` with `cave_reverb` (Freeverb tail + Biquad LPF telemetry) and a continuous `SpatialStreamHandle` waterfall emitter tracking listener distance and pan.
