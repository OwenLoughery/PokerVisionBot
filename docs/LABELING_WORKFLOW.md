# Labeling workflow

How phone videos of real cards became the labeled frames in `data/raw/own/`. Sessions 02, 03 and 04 went through
this pipeline. Session 01 was a smaller set of still photos taken earlier (see [COLLECTION_GUIDE.md](COLLECTION_GUIDE.md));
those photos aren't included in this repository.

The model was first trained on synthetic card images and misread our real deck, so the real data had to show
**our own deck at the angles a seated player actually sees**. Each session ends up with:

1. **One sharp, upright, full-resolution frame per camera angle per video.**
2. **A `cards.csv`** listing which cards are in each video, left to right.
3. **For training sessions only, corner boxes** for every visible card index, in YOLO format.

These frames become test and training data, so **a wrong frame is worse than a missing one.** A frame with no
cards in view, cards face down, or the wrong angle would teach the model the wrong thing, so an unclear angle is
left out.

## How the videos were recorded

All videos are vertical, shot from the player's seat looking at the cards. Every video follows a fixed route of
camera angles, always in this order:

| Folder | Angles, in order | What each angle is |
|---|---|---|
| `video_board/` | natural, high, low, close | **natural:** normal seated view. **high:** phone raised and pointed down. **low:** phone low, cards still visible. **close:** normal angle, closer to the cards |
| `video_hand/` | held, flat, peek | **held:** two cards held up the way you'd look at them. **flat:** cards tilted flatter in the hand. **peek:** cards face down with the edges lifted toward the player |

Board videos show 3, 4 or 5 cards in a row (flop, turn or river). Hand videos show 2 cards. In a session, each
of the 52 cards usually appears **once across the board videos** and **once across the hand videos**.

The camera keeps moving between angles, so finding the angles automatically didn't work well: about a quarter
came out wrong in a trial. **A person picks the times, and the scripts do the rest.**

Run every command from the repository root. Videos go in `data/raw/own/session_<number>_<Name>/video_board/`
and `.../video_hand/`. They're too large for Git, and `.gitignore` skips `.MOV` files.

## 1. Pick a time for each angle

```bash
python scripts/review_notebooks.py pick data/raw/own/<session>
```

This writes `data/derived/pick_frames_<session>.ipynb` (not tracked by Git). For each video it shows a
filmstrip, one frame every 0.5 s with its time in the corner, and a cell to fill in:

```text
PICK IMG_2296 | natural: 1 | high: 4 | low: 8 | close: 12.5
```

Choose a moment where the camera is steady and the cards are clearly in view. Leave an angle blank to skip it;
anything that isn't a number is skipped. The script never overwrites a pick notebook that already exists, so
filled-in times are safe.

## 2. Extract the frames

```bash
python scripts/extract_keyframes.py data/raw/own/<session>
```

Around each picked time, this keeps the sharpest full-resolution frame within ±0.25 s, rotated upright:

```text
frames/board/IMG_2296_1_natural.jpg   frames/hand/IMG_2311_1_held.jpg   ...
frames/keyframes.csv                  frames/picks.json
```

The picked times are copied into `frames/picks.json`, so the frames can be rebuilt from Git alone. `WARNING`
lines in the output flag videos with no times or unknown angle names.

## 3. Write down the cards: `cards.csv`

One row per video, with the cards **left to right** as they appear in the frame, read from the close (or high)
board frame and the held hand frame:

```text
file,condition,seat,distance,hand,street,cards,note
video_board/IMG_2296.MOV,board,front,,b1,flop,4h 2h Qs,no close angle
video_board/IMG_2298.MOV,board,front,,b2,turn,4c 8c Kh Ks,
video_board/IMG_2299.MOV,board,front,,b3,river,As Jh Kd 3d 10h,
video_hand/IMG_2311.MOV,hand,,,,preflop,9h 5c,no flat angle
video_hand/IMG_2312.MOV,hand,,,,preflop,2d 7h,
```

- **Card names:** rank then suit, with ranks `A K Q J 10 9 8 7 6 5 4 3 2` and suits `s h d c`, e.g. `10h` or `Qs`.
  These match the model's class names and the poker engine's input.
- **Board rows:** `condition` is `board`, `hand` is `b1`, `b2`, … in video order, and `street` is `flop`, `turn`
  or `river` for 3, 4 or 5 cards.
- **Hand rows:** `condition` is `hand` and `street` is `preflop`.
- **`note`:** anything odd, such as a skipped angle, a covered card or a repeated board.

These card lists are all that's needed to score a model by card name (`scripts/eval_cards.py`), which is how
the held-out test session (session 03) is scored. It has no boxes.

## 4. Check everything

```bash
python scripts/review_notebooks.py check data/raw/own/<session>
```

This writes `data/derived/check_<session>.ipynb`, which shows every frame per video with its labels and a zoomed
view of the board cards. At the top it lists invalid card names and any cards that are missing or repeated
across the session. A bad frame is fixed by changing its time in the pick notebook and rerunning step 2, and a
wrong label by editing `cards.csv`.

## 5. Corner boxes (training sessions only)

Sessions 02 and 04 were also labeled with boxes, because their frames are used for training. Like the public
synthetic datasets, the boxes mark each **printed corner index**, not the whole card, so one card can have two boxes.

1. **Draft boxes:** `python scripts/draft_boxes.py data/raw/own/<session>`

   The synthetic-only model often puts boxes on real corners but names them wrong (often the right rank with the
   wrong suit). Since `cards.csv` already says which cards are in each frame, left to right, the script keeps the
   model's boxes and renames them: it sorts the boxes left to right and picks the assignment of boxes to cards that
   best agrees with what the model read (exact name, then same rank, then same suit), with at most two corners per
   card. Boxes that fit nowhere are dropped.

2. **Correct them by hand in Label Studio:** `python scripts/label_studio.py setup data/raw/own/<session>`

   This creates a Label Studio project with every frame, the expected cards shown above each image, and the draft
   boxes already drawn in. Label Studio has to be running with local file serving enabled and its document root
   set to `data/raw/own`. The script reads `LABEL_STUDIO_URL` (default `http://localhost:8080`) and
   `LABEL_STUDIO_TOKEN` (a personal access token from Label Studio's account settings) from the environment.

3. **Export:** `python scripts/label_studio.py export data/raw/own/<session>`

   This saves the finished boxes as YOLO label files in `<session>/labels/`, one `.txt` per frame plus
   `classes.txt`. A frame that was skipped has no label file and stays out of training. In session 02 that was
   13 low-angle board frames.

## 6. From labeled frames to training data

`notebooks/04_build_train_v1.ipynb` and `notebooks/06_build_train_v2.ipynb` cut each labeled frame into crops
where the card corners come out about the size the model sees at prediction time, move the boxes into crop
coordinates, and mix the crops with a subset of the synthetic images. `scripts/train_v1.py` and
`scripts/train_v2.py` then fine-tune the synthetic-only model on the result.

## What's in Git

For each session: the extracted frames, `frames/keyframes.csv`, `frames/picks.json`, `cards.csv` and, for
training sessions, `labels/`. The videos and the pick and check notebooks in `data/derived/` are not.
