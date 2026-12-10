# Release checks

Test against an unmodified host; configure `PVC_HOST_ROOT` as documented in README.md.

| Rule | Enforcement |
| --- | --- |
| A release must enable when the frozen host exposes its native `track` module without a `threewheel.track` alias. | `python -m pytest tests/test_frozen_import.py -q`; Windows CI also builds/runs `tools/build_frozen_probe.py`. |
| UI flows must work inside the APP, with the editor beside the scene studio. | `tests/test_browser.py` checks navigation, editing, camera, application, persistence, no external requests/popups and disposal. |

Keep provenance and MIT notices when reusing upstream code. See docs/SOURCES.json.
