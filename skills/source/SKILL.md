# Source stage

1. Resolve source URL and project output directory.
2. Download source only after implementation phase approval.
3. Extract subtitle lines and cut boundaries.
4. Capture representative frames for editor review.
5. Call `report` during work; never block API thread.
6. Return subtitle count, cuts, duration, and file URLs.
