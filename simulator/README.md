# Three-node local simulator

This optional helper sends three example node payloads to the local Django API. It requires only Python's standard library.

1. Start the Django backend in one terminal.
2. In a second terminal run `python simulator/run_three_nodes.py`.
3. Open `http://127.0.0.1:8000/` and refresh the node-status panel.

It is a local software test harness, not the actual Wokwi Pico W firmware and not proof of cloud deployment.
