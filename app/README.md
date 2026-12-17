# App

The Streamlit interface: read your hand, then the board at each street, and show the poker engine's advice.

- `main.py`: the app. It calls `poker.analyze()` with the confirmed cards and the numbers you enter.
- `reader.py`: turns a photo into card names with the final model (`runs/train_v2/weights/best.pt`): hands at
  1280 px, keeping the two most confident distinct cards, and boards at 2560 px, sorted left to right.
- `examples/`: the four photos of the sample hand (`hand.jpg`, then `flop.jpg`, `turn.jpg` and `river.jpg`),
  taken for the demo and not used for training or evaluation. They are re-saved at the size the model reads them,
  with all photo metadata (location, time, device) removed. Sample photos are never logged.
- `requirements.txt`: what the app needs to run (CPU-only PyTorch, Ultralytics, Streamlit, eval7). Streamlit
  Community Cloud installs this file because it sits next to `main.py`; the tests in CI install it too.

Run it from the repository root, then open the Network URL it prints on a phone on the same Wi-Fi:

```bash
streamlit run app/main.py --server.address 0.0.0.0
```

Photos are read in memory and not saved. To keep each photo with what was read and confirmed, for checking the
reader, set `POKERVISIONBOT_LOG_DIR` first, for example to `data/derived/app_log` (Git ignores it):

```bash
POKERVISIONBOT_LOG_DIR=data/derived/app_log streamlit run app/main.py --server.address 0.0.0.0
# Windows PowerShell: $env:POKERVISIONBOT_LOG_DIR = "data/derived/app_log"; then the streamlit command
```

See the [main README](../README.md#run-it) for setup.
