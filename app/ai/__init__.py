"""Camera and AI implementations are deliberately deferred to Phases 3–5.

Future capture and inference workers must be separate, communicate through bounded
latest-frame buffers, and deliver results through Qt signals. Never block the GUI.
"""
