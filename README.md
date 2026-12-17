# PokerVisionBot

[![tests](https://github.com/OwenLoughery/PokerVisionBot/actions/workflows/tests.yml/badge.svg)](https://github.com/OwenLoughery/PokerVisionBot/actions/workflows/tests.yml)

## What this project is

A Texas Hold'em training tool that reads cards from a phone photo and explains the hand. A YOLO model,
fine-tuned on real photos of cards, finds and names the cards, and a poker engine turns them into the hand name,
draws and outs, chance of winning, pot odds, and a suggested action with the reasoning behind it.

It's built for learning and practice, not for real-money games.

The repository covers the whole path: collecting and labeling real photos, training the model and testing it on a
held-out session, the poker engine, and a Streamlit app that is tested in GitHub Actions and runs on Streamlit
Community Cloud.

**Try it out here:** [pokervisionbot.streamlit.app](https://pokervisionbot.streamlit.app/). To do a demo without cards
**try the sample hand**. If the app has been idle, it takes a minute to wake up.

## Key result

The card reader was tested on a session recorded by a different person, at a different table, with a different
phone, that was never used for training or for choosing between models. Training on real photos of the deck made
the biggest difference:

| Model | Trained on | Cards found | Frames with every card found | Wrong-name boxes |
|---|---|---:|---:|---:|
| quick_train | synthetic images only | 72.5% | 63 / 118 | 83 |
| train_v1 | + crops of one real session | 99.6% | 117 / 118 | 14 |
| **train_v2 (final)** | + crops of a second real session | **100%** | **118 / 118** | **1** |

- **Cards found** counts a card as found if the model names it anywhere in the frame, checked against a
  hand-verified list of the cards in each frame. It measures whether the cards are read correctly; it isn't a
  bounding-box metric like mAP.
- **Wrong-name boxes** are boxes that name a card that isn't in the frame.
- **Scope:** this is one held-out session of 118 frames (42 boards, 76 hands), shot with the **same Bicycle deck
  design** as the training sessions. It shows the model handles a new person, table and phone. It doesn't show how
  the model would do on a deck with different artwork.

![The same river from the held-out session, read by each of the three models](docs/images/final_test_one_frame.jpg)

*One river from the held-out session, read by each model. Green: a card that is in the frame. Red: a card that isn't.*

## How it works

```mermaid
flowchart LR
    A["Phone photo<br/>hand or board"] --> B["Streamlit app<br/>laptop or Streamlit Cloud"]
    B --> C["YOLO card reader<br/>hands at 1280 px, boards at 2560 px"]
    C --> D["Detected cards<br/>you confirm or fix them"]
    D --> E["Poker engine<br/>analyze()"]
    E --> F["Hand name, draws and outs,<br/>equity, pot odds, advice"]
```

The app works from one photo per street rather than live video: you photograph your two cards, then the board
at the flop, turn and river. Each read comes back with the model's boxes drawn on the photo, and you confirm or
fix the cards before the engine uses them, so a misread can't silently turn into bad advice. Single photos are
also the setting the card reader was tested in.

## The card reader: from synthetic to real data

1. **Synthetic data.** Two public synthetic playing-card datasets (20,000 images from Kaggle and 10,100 from
   Roboflow) were audited for class mapping, label format, duplicates and leakage between splits, then merged
   ([`01_dataset_audit`](notebooks/01_dataset_audit.ipynb)). Both label each printed **corner index** rather than
   the whole card, so the model detects corners, and one card can produce two boxes.
2. **The synthetic-to-real gap.** A YOLO11n model trained on 4,000 of those images scored 0.99 mAP50 on synthetic
   validation, but found only 0–56% of the board cards in a 22-photo pilot of real cards
   ([`02_quick_test`](notebooks/02_quick_test.ipynb)). Most errors were misreads of the real deck's index font
   (a 3 read as a 2, clubs read as spades), and board corners were too small at 1280 px.
3. **Real data.** The main sessions were recorded as phone video at a real table, following a fixed route of camera
   angles. One sharp frame was kept per angle, and the cards in each video were written down and checked. Two
   sessions were then labeled with corner boxes: an earlier model drafted the boxes, the known card list
   renamed them, and they were corrected by hand in Label Studio ([labeling workflow](docs/LABELING_WORKFLOW.md)).
4. **Fine-tuning on crops.** Labeled frames were cut into crops where the corners come out about the size the
   model sees at prediction time, then mixed with synthetic images
   ([`04`](notebooks/04_build_train_v1.ipynb), [`06`](notebooks/06_build_train_v2.ipynb)). train_v1 added one
   real session and train_v2 a second ([`05_compare_models`](notebooks/05_compare_models.ipynb) compares the first two).
5. **Held-out test.** Julien's session (`session_03_Julien`) was set aside before any training and scored once at the end
   ([`07_final_test`](notebooks/07_final_test.ipynb)).

| Session | Frames | Labels | Used for |
|---|---:|---|---|
| `session_01` (pilot) | 22 photos | card names | first look at the synthetic-only model |
| `session_02_Owen` | 132 | card names and corner boxes | training (train_v1 and train_v2) |
| `session_04_Matteo` | 120 | card names and corner boxes | train_v1's real-data check, then training (train_v2) |
| `session_03_Julien` | 118 | card names | final held-out test only |

The pilot photos aren't included in this repository, for privacy; notebook 02 keeps the results from that run.
Sessions 02–04 are all here.

**Input size matters.** Board photos are read at 2560 px and hand photos at 1280 px. In the held-out session,
reading hands at 2560 dropped the final model to 74% of cards found, because the corners came out larger than
anything it saw in training.

![Cards found by camera angle and wrong-name boxes for each model on the held-out session](docs/images/final_test_by_angle.png)

## The poker engine

`poker/` takes the confirmed card names plus what you enter (table size, your seat, players in the hand, the pot
and the amount to call) and returns:

| Output | How it's computed |
|---|---|
| Hand name, e.g. "Two pair, kings and sixes" | [eval7](https://pypi.org/project/eval7/) ranks the best five cards |
| Draws and outs, e.g. "Flush draw: 9 outs" | Tries every unseen card as the next card, and skips cards that improve the board as much as your hand |
| Chance of winning against each possible number of opponents | Exact enumeration heads-up on the turn and river, Monte Carlo sampling otherwise (20,000 deals, with a margin of error). Opponents who raised or bet big can be dealt only hands from a strong range |
| Preflop advice and raise sizes | A published 6-max starting-hand chart ([PokerSkill](https://www.pokerskill.com/charts/opening-ranges/)) mapped onto tables of 2–9 players |
| Preflop strength table | Every starting hand against 1–8 random opponents, precomputed and checked against [DeucesCracked's published equities](https://www.deucescracked.com/blog/texas-holdem-equity-vs-random-opponents-by-hand-data) |
| Pot odds and the expected value of calling | `to_call / (pot + to_call)` |
| Postflop advice | Fold, check, call, bet or raise from your equity compared with the pot odds and your fair share of the pot, with a bet or raise size and a one-line reason |

The advice is rules-based training guidance, not game-theory-optimal play.

## The app

`app/main.py` is a Streamlit app. It can run on a laptop, with the phone opening it in a browser on the same
Wi-Fi network, or on Streamlit Community Cloud. One hand goes like this:

1. **Set up:** players at the table and the big blind (sidebar), and how many players act before you.
2. **Your cards:** take a photo of your two cards and tap **Read my cards**. The photo comes back with the
   model's boxes, and the two cards are filled in, ready to fix if needed. You then see the starting-hand chart's
   suggestion and your chance of winning by number of opponents.
3. **The board:** take a photo of the board and tap **Read the flop** (then the turn and river). You get the hand
   name, draws and outs, and updated equity. If a card from an earlier read goes missing, the app warns you.
4. **Your turn:** switch on **It's my turn** and enter the opponents still in, the pot and the amount to call to
   get pot odds and a suggested action with its reason.

No cards nearby? **Try the sample hand** plays one hand from four photos: your cards (A♠ J♠), then **Read the
sample flop**, **turn** and **river**. Each photo goes through the same model and engine as an uploaded one, so you
see the real detections and the analysis update street by street, or you can upload your own photos at any point.
The sample photos were taken for this demo; they aren't part of the evaluation above. Cards can also be entered by
hand.

Photos are read in memory and not saved. Saving them, with what was read and confirmed, is only for checking
the reader during development and has to be turned on with `POKERVISIONBOT_LOG_DIR` ([app README](app/README.md)).

## Testing

`pytest` runs 227 tests on the poker engine, the reader's photo logic and the app. They cover:

- **Hand names:** the wheel straight, kickers, and a board that plays.
- **Equity:** AA against one opponent (about 85%), exact river results, and sampled results checked against exact counts.
- **Preflop:** every starting-hand chart range checked against the share of hands its source states, and the
  strength table checked against DeucesCracked to within 1 percentage point.
- **Postflop:** draws and outs (including outs that only help the board), the advice rules, and bet and raise sizes.
- **End to end:** `analyze()` on every street.
- **Rules on random situations:** 300 random hands and 5,000 random advice inputs checked for contradictions, such as
  folding when checking is free or raising to less than the bet you face.
- **The app:** Streamlit's AppTest runs `app/main.py` with the final model. The sample hand is read street by
  street, an uploaded photo is read but not saved, with logging turned on uploads are saved and sample photos
  aren't, and typing part of a board by hand doesn't crash the page.

GitHub Actions ([`tests.yml`](.github/workflows/tests.yml)) runs the same tests on Linux with Python 3.12 on every
push and pull request to `main`, installing only the app's requirements, the same file Streamlit Cloud uses.

The card reader is evaluated separately by card name with `scripts/eval_cards.py`, as in the notebooks.

## Run it

Use **Python 3.12**: eval7, the hand evaluator, doesn't have ready-made Windows or Mac installers for newer versions.

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt    # for an NVIDIA GPU, install PyTorch with CUDA from pytorch.org first
pytest
```

The final model weights are in the repository (`runs/train_v2/weights/best.pt`, 5.5 MB), so nothing else needs
to be downloaded to run the app. A GPU is optional; on a laptop CPU, reading one photo took under a second.

**Start the app** from the repository root:

```bash
streamlit run app/main.py --server.address 0.0.0.0
```

Streamlit prints a Network URL such as `http://192.168.1.20:8501`. Open it in the phone's browser while the phone
is on the same Wi-Fi as the laptop. When you tap the photo upload on the phone, it offers to take a photo with the
camera. On Windows, allow Python through the firewall for private networks if it asks.

**Deploy on Streamlit Community Cloud** with this repository, branch `main`, main file `app/main.py` and
Python 3.12. Cloud installs [`app/requirements.txt`](app/requirements.txt), which sits next to the main file:
CPU-only PyTorch, Ultralytics' headless-OpenCV build, Streamlit and eval7, rather than the full training setup.

**Reproduce the final test** (inference only, no training):

```bash
python scripts/eval_cards.py data/raw/own/session_03_Julien runs/train_v2/weights/best.pt
```

This writes per-frame results to `runs/eval/train_v2/session_03_Julien/`. Running it from this repository gives
the same 118 of 118 frames and 1 wrong-name box. The synthetic datasets in `data/raw/` aren't in Git and are only
needed to retrain; [`01_dataset_audit`](notebooks/01_dataset_audit.ipynb) explains how to download them.

## Repository guide

```text
app/         the Streamlit app, the card reader (photo -> card names), sample-hand photos, runtime requirements
poker/       the poker engine; the app calls poker.analyze()
scripts/     data preparation, labeling tools, training, evaluation, and the preflop strength table
notebooks/   the analysis, numbered in the order it happened
tests/       pytest tests for the poker engine, the reader and the app
.github/     the GitHub Actions workflow that runs the tests
docs/        the photo collection guide and the labeling workflow
data/raw/own/  our real sessions: frames, card lists and corner labels (downloaded datasets aren't in Git)
runs/        only the final model (train_v2/weights/best.pt) is in Git
```

| Notebook | What it shows |
|---|---|
| `01_dataset_audit` | The synthetic datasets: checks for labels, duplicates and leakage, and how they were merged |
| `02_quick_test` | The first synthetic-only model on the first real photos |
| `03_eval_session_02` | That model on the first labeled video session |
| `04_build_train_v1` | Building training set v1 from crops of real frames |
| `05_compare_models` | The synthetic-only model vs train_v1 on a second person's frames |
| `06_build_train_v2` | Building training set v2 with a second labeled session |
| `07_final_test` | All three models on the held-out session |

Each notebook's first code cell switches to the repository root, so paths like `data/raw/own/...` work.

## Limitations

- **One deck design.** Every real session used the same Bicycle deck design, so performance on other deck
  artwork is untested.
- **One test session.** 118 frames show a low error rate, not a zero one.
- **Synthetic validation during training.** The training curves are measured on synthetic images; only the
  held-out session measures real performance.
- **Snapshots, not live video.** Each street needs a photo, and the cards are confirmed by hand.
- **Simplified opponents.** Equity assumes opponents hold random hands unless you mark them as having shown
  strength, and pot odds ignore bets still to come.

## Team and contributions

PokerVisionBot started as a three-person final project for DATA 4620. The commit history keeps everyone's
original authorship.

- **Owen Loughery:** system design and integration. On the vision side: the data collection protocol, the
  labeling workflow and tools, the dataset audit, and all of the model training and evaluation (scripts and
  notebooks). The Streamlit app and card reader. Most of the poker engine: card handling, the `analyze()`
  interface, preflop advice and the strength table, opponent ranges, pot odds, and later additions to the
  equity and postflop code.
- **Julien:** hand ranking and naming (`poker/evaluate.py`) and the core equity calculator (`poker/equity.py`),
  with their tests, and the data session used as the held-out test set.
- **Matteo:** draw and outs detection and the postflop decision rules (`poker/postflop.py`), with their tests,
  and the data session used to train the final model.
