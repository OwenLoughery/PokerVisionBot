# App

The Streamlit interface: read your hand, then the board at each street, and show the poker engine's advice.

- `main.py`: the app. It calls `poker.analyze()` with the confirmed cards and the numbers you enter.
- `reader.py`: turns a photo into card names with the final model (`runs/train_v2/weights/best.pt`): hands at
  1280 px, keeping the two most confident distinct cards, and boards at 2560 px, sorted left to right.

Run it from the repository root, then open the Network URL it prints on a phone on the same Wi-Fi:

```bash
streamlit run app/main.py --server.address 0.0.0.0
```

Each photo and what was read and confirmed are saved to `data/derived/app_log/<date>/`, which Git ignores.
See the [main README](../README.md#run-it) for setup.
