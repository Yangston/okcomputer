# Target calibration

Mount the camera where it will remain during use. A moved camera invalidates the relationship between image coordinates and physical devices.

Run `uv run gesture-room calibrate-zones --names lamp fan`. Left click polygon vertices around the visible device or its generous interaction zone. Right click or `u` undoes, Enter closes the current polygon after at least three vertices, and Esc cancels the whole run. Coordinates are divided by image width/height before YAML storage, so resolution changes do not alter placement. The tool writes to a temporary file, validates it, backs up an existing file with a UTC timestamp, then replaces it.

Start with large, separated shapes. Use ray mode when the extended index direction is stable; use zone mode when putting the fingertip into a large non-overlapping region is easier. Avoid overlapping polygons because close scores are deliberately rejected as ambiguous.
