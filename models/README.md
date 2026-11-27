# LEAP Model

The experiments use the LEAP area **`TEST 24`**, a China power-sector model with a
`Business as Usual` scenario and an `Optimization` scenario whose electricity
generation module is solved by NEMO.

The `.leap` file is not distributed in this repository. To reproduce the study:

1. Obtain `TEST 24.leap` and place it here (it is ignored by git).
2. In LEAP, use *Area > Install* to import it so it appears under your LEAP Areas.
3. Make sure `leap_model_path` in `configs/leap_area.json` matches the area name.
