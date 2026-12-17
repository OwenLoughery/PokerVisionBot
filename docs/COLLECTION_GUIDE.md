# Photo collection guide

The protocol for photographing real card tables, used for the first real-data session (`session_01`, a 22-photo
pilot of 12 boards and 10 held hands; the photos aren't included in this repository, for privacy, and
[notebook 02](../notebooks/02_quick_test.ipynb) keeps the results). The photos are meant to look like real use of the app:
taken sitting down, with the phone held upright. Later sessions switched to video, which gives several camera
angles per deal; that process is in [LABELING_WORKFLOW.md](LABELING_WORKFLOW.md).

## Camera settings
- **iPhone:** Settings → Camera → Formats → **Most Compatible**, so photos save as JPEG.
- **Video:** 4K (Settings → Camera → Record Video).
- **Camera:** the normal 1x lens, with no zoom, Portrait mode or flash.
- **Light and lens:** a good light and a clean lens.

## What to shoot

| What | How many | How |
|---|---|---|
| Board | 60–80 | 10 boards, each shot from 3–4 seats, close and far |
| Held | 15 | Two cards held up toward the camera |
| Flat | 10 | Two cards face up on the table in front of you |
| Video | 1 | About 30 s from your seat while you deal the flop, turn and river |
| Single cards | 52 | One photo per card (see below), once per deck |

**Boards:** deal 3, 4 or 5 cards in a row, using a different number each time. Take two photos (one close, one
farther back) from each of these seats:
- **front:** straight on, facing the row of cards
- **left / right:** at the side of the table, so the cards look turned
- **far:** at the far end of the table, if it's long enough

Then deal a new board. Don't put used cards back until the deck runs out, so every card shows up.

**Held and flat:** use cards that haven't come up much yet.

**Mix it up:** vary how high and how tilted the phone is, the lighting, and how neatly the cards are laid out.
Let cards overlap a little, cover one with a finger now and then, and include the deck in some shots.

**Skip:** photos looking straight down, photos taken from across the table, and anything too blurry to read.

## Single-card photos
Once per deck, one photo of every card by itself:
- **Background:** a plain, dark one, such as a dark shirt or cloth.
- **Angle:** from directly above, with the whole card in the frame and some background showing around it.
- **Focus and light:** sharp, with no glare or strong shadows.
- **Order:** **spades A, 2–10, J, Q, K**, then **hearts**, **diamonds** and **clubs** the same way, so each photo's
  card is known from its position. Delete any photo that gets retaken.

## Labels: `cards.csv`
Each session has its own folder under `data/raw/own/`, with a subfolder per kind of shot:

```text
data/raw/own/session_XX/
├── board/  held/  flat/  video/  single/
├── cards.csv
└── notes.txt
```

`cards.csv` has one line for every photo and video, listing its cards **left to right as they look in the photo**.
Every line is checked against its photo by eye.

```text
file,condition,seat,distance,hand,street,cards,note
board/IMG_3001.JPG,board,front,close,b1,turn,4c Ah 3s Qd,
board/IMG_3002.JPG,board,front,far,b1,turn,4c Ah 3s Qd,
board/IMG_3003.JPG,board,left,close,b1,turn,4c Ah 3s Qd,
held/IMG_3050.JPG,held,,,,preflop,Qh Ah,slight blur
flat/IMG_3065.JPG,flat,,,,preflop,10d Ad,
video/IMG_3080.MOV,video,front,,v1,river,Ks 6c 9d 2c 10h,
```

- **Card names:** rank then suit: `A K Q J 10 9 … 2` with `s h d c`, e.g. `10h` or `Qs`.
- **`hand`:** the same label for every photo of one board (`b1`, `b2`, …).
- **`note`:** anything odd, such as a covered card or blur.
- **Single-card photos** don't need lines in `cards.csv`.

**`notes.txt`** is a few lines with the date, the table (wood, felt, …), the lighting, the phone model and the deck
(brand and back color).
