# PokerVisionBot

[![tests](https://github.com/OwenLoughery/PokerVisionBot/actions/workflows/tests.yml/badge.svg)](https://github.com/OwenLoughery/PokerVisionBot/actions/workflows/tests.yml)

## Project Overview

PokerVisionBot is a Texas Hold'em training tool that uses photos of playing cards to analyze a poker hand. A YOLO model trained on photos of real cards detects and identifies the cards, and a poker engine uses them to determine your hand, draws and outs, chance of winning, pot odds, and recommended action with an explanation.

The goal of this project is to help people learn and practice poker, not to assist with real money games.

This repository includes the entire development process, from collecting and labeling data to training and evaluating the model, building the poker engine, and integrating everything into a Streamlit app. The app is tested through GitHub Actions and hosted on Streamlit Community Cloud.

**Try it out here:** [pokervisionbot.streamlit.app](https://pokervisionbot.streamlit.app/). If you don't have cards with you, **try the sample hand**. The app may take a minute to load if it hasn't been used recently.

## Key result

The card detection model was evaluated on a session recorded by a different person, at a different table, and with a different phone. This session was not used for training or model selection. Adding photos of real cards to the training data led to a substantial improvement in performance:

| Model | Trained on | Cards found | Frames with every card found | Boxes with incorrect card names |
|---|---|---:|---:|---:|
| quick_train | synthetic images only | 72.5% | 63 / 118 | 83 |
| train_v1 | + crops of one real session | 99.6% | 117 / 118 | 14 |
| **train_v2 (final)** | + crops of a second real session | **100%** | **118 / 118** | **1** |

- **Cards found:** a card is counted as found if the model correctly identifies it anywhere in the frame. This is checked against a manually verified list of cards in each frame. The metric measures how well the model identifies cards rather than how accurately it draws bounding boxes, which is what metrics like mAP measure.
- **Boxes with incorrect card names:** detections that identify a card that is not actually present in the frame.
- **Scope:** the held-out test consists of 118 frames (42 boards and 76 hands) taken using the **same Bicycle deck design** as the training sessions. The results show that the model performs well with a new person, table and phone, but performance on decks with different artwork has not been tested.

![The same river from the held-out session, read by each of the three models](docs/images/final_test_one_frame.jpg)

*An example of how each model performed on the same river from the held-out session. Green boxes represent cards that are present in the frame, while red boxes represent cards that are not.*

## How it works

```mermaid
flowchart LR
    A["Phone photo<br/>hand or board"] --> B["Streamlit app<br/>laptop or Streamlit Cloud"]
    B --> C["YOLO card reader<br/>hands at 1280 px, boards at 2560 px"]
    C --> D["Detected cards<br/>you confirm or fix them"]
    D --> E["Poker engine<br/>analyze()"]
    E --> F["Hand name, draws and outs,<br/>equity, pot odds, advice"]
```

The app uses individual photos rather than live video. You start by taking a photo of your two cards, then take a photo of the board at the flop, turn and river. After each photo, the app displays the detected cards along with their bounding boxes. You can confirm or correct the cards before they are passed to the poker engine, preventing incorrect detections from affecting the analysis. Using individual photos also reflects how the model was evaluated.

## The card reader: from synthetic to real data

1. **Synthetic data.** Two public datasets of synthetic playing cards (20,000 images from Kaggle and 10,100 from Roboflow) were checked for class mapping, label formatting, duplicates and data leakage before being combined ([`01_dataset_audit`](notebooks/01_dataset_audit.ipynb)). Both datasets label the printed **corner index** rather than the entire card, so the model detects individual corners and can produce two bounding boxes for a single card.
2. **The gap between synthetic and real data.** A YOLO11n model trained on 4,000 synthetic images achieved an mAP50 of 0.99 on synthetic validation data. However, it only found 0–56% of the board cards in an initial test of 22 real photos ([`02_quick_test`](notebooks/02_quick_test.ipynb)). Most errors came from differences in the font and suit symbols on the real deck, such as confusing a 3 with a 2 or clubs with spades. The corners of cards on the board were also too small at 1280 px.
3. **Real data.** We recorded videos of real poker hands and boards using our phones, following a consistent sequence of camera angles. One clear frame was selected from each angle, and the cards shown in each video were recorded and verified. Two sessions were labeled by using an earlier model to generate initial bounding boxes, correcting the card names using the known card lists, and manually reviewing the boxes in Label Studio ([labeling workflow](docs/LABELING_WORKFLOW.md)).
4. **Fine-tuning on crops.** The labeled frames were cropped so that the card corners were approximately the same size as they would be during inference. These crops were then combined with synthetic images for training ([`04`](notebooks/04_build_train_v1.ipynb), [`06`](notebooks/06_build_train_v2.ipynb)). The train_v1 model used data from one real session, while train_v2 added data from a second session ([`05_compare_models`](notebooks/05_compare_models.ipynb) compares the first two models).
5. **Held-out test.** Julien's session (`session_03_Julien`) was set aside before training began and was only used for the final evaluation ([`07_final_test`](notebooks/07_final_test.ipynb)).

| Session | Frames | Labels | Used for |
|---|---:|---|---|
| `session_01` (pilot) | 22 photos | card names | initial evaluation of the model trained on synthetic data |
| `session_02_Owen` | 132 | card names and corner boxes | training (train_v1 and train_v2) |
| `session_04_Matteo` | 120 | card names and corner boxes | evaluation of train_v1 on real data, then training (train_v2) |
| `session_03_Julien` | 118 | card names | final held-out test only |

The original pilot photos are not included in this repository for privacy reasons, but the results are still available in notebook 02. All three remaining sessions are included.

**Input size matters.** Board photos are processed at 2560 px, while hand photos are processed at 1280 px. When hand photos from the held-out session were processed at 2560 px, the final model's card detection rate dropped to 74%. This was because the card corners became larger than those the model had seen during training.

![Cards found by camera angle and wrong-name boxes for each model on the held-out session](docs/images/final_test_by_angle.png)

## The poker engine

`poker/` takes the confirmed cards along with information entered by the user, including table size, position, players remaining in the hand, pot size and the amount to call. It uses this information to calculate the following:

| Output | How it's computed |
|---|---|
| Hand name, e.g. "Two pair, kings and sixes" | [eval7](https://pypi.org/project/eval7/) ranks the best possible five card hand |
| Draws and outs, e.g. "Flush draw: 9 outs" | Tests every unseen card as the next possible card and excludes cards that improve the board as much as your hand |
| Chance of winning against each possible number of opponents | Uses exact enumeration for heads-up situations on the turn and river, and Monte Carlo simulation otherwise (20,000 deals, with a margin of error). Opponents who have raised or made large bets can be assigned a stronger range of hands |
| Preflop advice and raise sizes | Uses a published 6-max starting hand chart ([PokerSkill](https://www.pokerskill.com/charts/opening-ranges/)) adapted to tables of 2–9 players |
| Preflop strength table | Calculates the equity of every starting hand against 1–8 random opponents in advance and checks the results against [DeucesCracked's published equities](https://www.deucescracked.com/blog/texas-holdem-equity-vs-random-opponents-by-hand-data) |
| Pot odds and the expected value of calling | `to_call / (pot + to_call)` |
| Postflop advice | Recommends folding, checking, calling, betting or raising based on your equity, pot odds and fair share of the pot. It also provides a suggested bet or raise size and a short explanation |

The recommendations are based on poker strategy rules intended to help users learn the game. They are not intended to represent game theory optimal (GTO) play.

## The app

`app/main.py` is a Streamlit app that can be run locally on a laptop and accessed from a phone on the same Wi-Fi network. It can also be accessed through Streamlit Community Cloud.

1. **Set up:** enter the number of players at the table, the big blind in the sidebar, and how many players act before you.
2. **Your cards:** take a photo of your two cards and tap **Read my cards**. The app displays the photo with the detected bounding boxes and automatically fills in the cards, which can be corrected if needed. It then shows the recommendation from the starting hand chart and your chance of winning against different numbers of opponents.
3. **The board:** take a photo of the board and tap **Read the flop**, followed by the turn and river as the hand progresses. The app updates your hand name, draws, outs and equity. It also warns you if a previously detected board card is missing from a new photo.
4. **Your turn:** turn on **It's my turn** and enter the number of remaining opponents, the pot size and the amount to call. The app calculates your pot odds and recommends an action, along with an explanation.

If you don't have a deck of cards, **Try the sample hand** lets you play through a complete hand using four photos. You start with A♠ J♠ and progress through the hand using **Read the sample flop**, **turn** and **river**. Each photo goes through the same model and poker engine as a regular upload, so you can see the actual detections and how the analysis changes throughout the hand. You can also switch to your own photos at any point.

The sample photos were taken specifically for the demo and were not included in the model evaluation. Cards can also be entered manually.

Uploaded photos are processed in memory and are not saved by default. During development, photos and their detected and confirmed cards can be saved for debugging by enabling `POKERVISIONBOT_LOG_DIR` ([app README](app/README.md)).

## Testing

`pytest` runs 227 tests covering the poker engine, photo processing and the Streamlit app. These include:

- **Hand names:** wheel straights, kickers and situations where the best hand is entirely on the board.
- **Equity:** AA against one opponent (about 85%), exact river calculations, and comparisons between simulated equity and exact results.
- **Preflop:** each range in the starting hand chart is checked against its published percentage of starting hands. The strength table is also checked against DeucesCracked to within 1 percentage point.
- **Postflop:** draws and outs, including cards that only improve the board, along with the decision rules and bet and raise sizes.
- **End to end:** the `analyze()` function across every street.
- **Randomized testing:** 300 random hands and 5,000 random advice inputs are checked for inconsistent recommendations, such as folding when checking is free or raising to less than the current bet.
- **The app:** Streamlit's AppTest runs `app/main.py` with the final model to verify that the sample hand works on every street, uploaded photos are not saved by default, logging saves uploaded photos but not sample photos, and manually entering an incomplete board does not crash the app.

GitHub Actions ([`tests.yml`](.github/workflows/tests.yml)) runs these tests on Linux with Python 3.12 whenever there is a push or pull request to `main`. It installs the same app requirements used by Streamlit Community Cloud.

The card detection model is evaluated separately using `scripts/eval_cards.py`, which measures performance based on the detected card names, as shown in the notebooks.

## Run it

Use **Python 3.12**, since eval7 does not have prebuilt packages for newer Python versions on Windows or Mac.

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt    # for an NVIDIA GPU, install PyTorch with CUDA from pytorch.org first
pytest
```

The final model weights are included in the repository (`runs/train_v2/weights/best.pt`, 5.5 MB), so there is no need to download or train a separate model. A GPU is not required. In local testing, processing a single photo took less than a second on a laptop CPU.

**Start the app** from the repository root:

```bash
streamlit run app/main.py --server.address 0.0.0.0
```

Streamlit will display a Network URL such as `http://192.168.1.20:8501`. Open this URL in your phone's browser while connected to the same Wi-Fi network as your laptop. When selecting a photo to upload, you will have the option to take one directly with your phone's camera. On Windows, you may need to allow Python through the firewall for private networks.

**Deploy on Streamlit Community Cloud** using this repository, the `main` branch, `app/main.py` as the main file and Python 3.12. Streamlit Cloud installs the dependencies listed in [`app/requirements.txt`](app/requirements.txt), which includes the CPU version of PyTorch, Ultralytics with headless OpenCV, Streamlit and eval7. This avoids installing the additional packages needed for model training.

**Reproduce the final test** (inference only, no training):

```bash
python scripts/eval_cards.py data/raw/own/session_03_Julien runs/train_v2/weights/best.pt
```

The results for each frame are saved to `runs/eval/train_v2/session_03_Julien/`. Running this command reproduces the final results of 118 out of 118 frames with every card found and one box with an incorrect card name. The synthetic datasets in `data/raw/` are not included in Git and are only needed if you want to retrain the model. Instructions for downloading them are available in [`01_dataset_audit`](notebooks/01_dataset_audit.ipynb).

## Repository guide

```text
app/         Streamlit app, card detection, sample hand photos and app requirements
poker/       poker engine; the app calls poker.analyze()
scripts/     data preparation, labeling tools, training, evaluation and the preflop strength table
notebooks/   analysis and experiments in the order they were completed
tests/       pytest tests for the poker engine, card detection and app
.github/     GitHub Actions workflow for automated testing
docs/        photo collection guide and labeling workflow
data/raw/own/  real data collected for the project: frames, card lists and corner labels (downloaded datasets are not in Git)
runs/        final model weights (train_v2/weights/best.pt)
```

| Notebook | What it shows |
|---|---|
| `01_dataset_audit` | Reviewing the synthetic datasets for label issues, duplicates and leakage before combining them |
| `02_quick_test` | Evaluating the initial model trained on synthetic data using real photos |
| `03_eval_session_02` | Evaluating the initial model on the first labeled video session |
| `04_build_train_v1` | Building the first training dataset using crops from real frames |
| `05_compare_models` | Comparing the initial model with train_v1 using frames collected by a second person |
| `06_build_train_v2` | Building the second training dataset using an additional labeled session |
| `07_final_test` | Evaluating all three models on the held-out session |

The first code cell in each notebook sets the working directory to the repository root so that relative paths such as `data/raw/own/...` work correctly.

## Limitations

- **One deck design.** All real data was collected using the same Bicycle deck design. The model has not been tested on decks with different artwork.
- **One test session.** Although the model performed well on the 118 held-out frames, more testing would be needed to determine how consistently it performs in other settings.
- **Synthetic validation during training.** The validation metrics recorded during training are based on synthetic images. The held-out session provides a separate evaluation using real photos.
- **Individual photos rather than live video.** A new photo is needed at each street, and the detected cards need to be confirmed by the user.
- **Simplified opponent behavior.** Equity calculations assume opponents have random hands unless the user indicates that an opponent has shown strength. Pot odds calculations also do not account for future bets.

## Team and contributions

PokerVisionBot originally started as a final project for DATA 4620 that I worked on with two other students. The original authorship of everyone's contributions is preserved in the commit history.

- **Owen Loughery:** I worked on the overall system design and integration. I did all the work on the computer vision side which included developing the data collection and labeling workflows, building labeling tools, auditing the datasets, and completing all model training and evaluation. I also built the Streamlit app and integrated the card detection model with the poker engine. My contributions to the poker engine included card handling, the `analyze()` interface, preflop recommendations, the preflop strength table, opponent ranges, pot odds, and later improvements to the equity and postflop calculations.
- **Julien:** implemented hand ranking and naming (`poker/evaluate.py`) and the equity calculator (`poker/equity.py`), along with their tests. He also collected the data used for the final held-out test.
- **Matteo:** implemented draw and outs detection and the postflop decision rules (`poker/postflop.py`), along with their tests. He also collected the additional data used to train the final model.
