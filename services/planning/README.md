# Planning Service

Fleet-level path planning using global ESDF.

## Features
- OMPL-based path planning
- Multi-robot coordination
- Collision avoidance using ESDF from digital twin

## Inputs
- `/twin/global_map` - ESDF for planning
- Planning requests via dispatch

## Outputs
- `/planner/waypoints` - Waypoint trajectories
