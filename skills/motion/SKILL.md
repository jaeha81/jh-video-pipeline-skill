# Motion cards

Render 1080p silent motion scenes for long-form card footage in the 현장 수첩 look (`notebook.py`).

1. Use `render_card(text, seconds, out, scene=None, cues=None)`. `cues` are the spoken sentences with times relative to the scene start.
2. Keep video settings compatible with `skills/render/run.py` concat output.
3. The frame is fixed: paper, notebook holes, JH mark, chapter label, chapter ticks. Only the zone `X0..X1`, `Y0..Y1` changes. Below `Y1` belongs to the one-line subtitle strip.
4. Colors are one set: paper, ink, and gold on the one thing being said now.
5. Scenes: keyword, compare, steps, flow, loop, terminal, chat, stack, hub, phone, layers, bars, clip, end. Short cells are 11 characters or fewer, titles and lines 16; invalid data falls back to a short keyword, never the whole sentence.
6. A cell written `text@phrase` appears when `phrase` is heard. Without it, cells are spaced evenly.
7. A hand-written episode plan lives in `docs/`, applied with `scripts/apply_scene_plan.py`, which stops if a phrase is not in the speech.
