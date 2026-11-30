# 0041 A Claude image check for small objects, measured against OWLv2

Status: proposed. Date: 2026-11-30. Area: perception.

## Question

Decision 0006 plans that Claude on Amazon Bedrock confirms an object from a single image, after the detector reports a likely match. Decision 0035 measured OWLv2 in rendered training houses. If the agent asks Claude Haiku 4.5 "is there a key chain in this frame?", how often is the answer right, by the size and the distance of the object, next to OWLv2 on the same frames? Should the agent use the check, alone or after OWLv2?

## Decision

This record is a proposal. The owner decides.

1. **Proposed: no Claude image check in the agent for now. OWLv2 stays the only detector.** As a yes or no detector, Claude and OWLv2 are level within the noise when OWLv2 says yes as often as Claude in frames with no object. OWLv2 costs nothing, takes 160 ms for each frame, and gives a box. Claude costs 0.13 US cents and a median of 0.77 s for each frame and kind, and gives no position. As a second check after OWLv2, Claude passes 36 of 61 false detections, so it removes less than half of them.
2. **The measurement stays in the repository.** `perception/claude_check.py run` asks Claude Haiku 4.5 about 300 pairs of a frame and an object kind, plus 60 false detections of OWLv2, and appends each answer to `claude-checks.jsonl` next to the frames. A second run asks only the pairs that have no answer yet, and it stops before `--max-cost`. `perception/claude_check.py report` scores the answers against the instance masks, puts OWLv2 next to them, and draws the picture. It runs in WSL from the perception project, with the AWS credentials that Windows passes through `WSLENV`. `docs/stack.toml` gives the reason for `boto3`.

## Options that lost

- **Claude Haiku 4.5 as the detector of each look.** On 210 frames with the object, it said yes in 65.2%. OWLv2, set to say yes as often as Claude in frames with no object, put a box on the object in 71.9%, 6.7 points more, but the 95% interval runs from −0.5 to +13.8 points, and from −6.2 to +14.3 when the threshold is also set again in each draw. Claude said yes in 13.3% of 90 frames with no object. So Claude gives no gain over the free detector, and it gives no position.
- **Claude as a second check after OWLv2, as decision 0006 planned.** It said yes for 76 of the 88 true detections of OWLv2 (86.4%) and for 36 of 61 false detections (59.0%). So it removes about 4 of 10 false detections and loses about 1 of 7 true ones. Of the 36 false detections that it passed, 10 were "television", 3 "desk lamp", 3 "soap bottle", 3 "vase", and 17 other kinds. In one of the television frames, the thing is a framed picture on a wall.
- **A larger Claude model.** Not measured. Claude Haiku 5.5 is not available on this account (quota 0 on 29 November), and a larger model costs more for each frame.
- **Free text instead of yes or no.** A list of the things in a frame needs a match from words to the kinds of ProcTHOR and has more ways to fail. A yes or no answer is one token to score.

## How I measured

- Frames: the 4,800 frames of decision 0035, 50 ProcTHOR training houses, cameras at 0.3 m and 1 m, 1280 by 720 pixels. No new frame was rendered.
- Pairs: each pair of a frame and a small-object kind of its house. A pair has "the object in the frame" when a small object of that kind has 20 pixels or more in the mask, and "no object" when no object of that kind has a pixel in the frame. There are 106,011 such pairs: 10,308 with the object and 95,703 with no object. A seed of 1 chose 15 pairs with the object for each camera height and each of the 7 distance bands of decision 0035, 210 in all, and 45 pairs with no object for each height, 90 in all. Each distance band has the same weight, so a share over the 210 is a mean over the bands, not over all pairs: most pairs in the houses are at 2 to 8 m. A second draw chose 60 more pairs with no object where OWLv2 said yes. With the 1 such pair in the 90, that gives 61 false detections of OWLv2.
- Question, with the frame as a JPEG: "This photo is from the camera of a small robot in a home. Is there a {name} anywhere in the photo, even if it is small or far away? Answer with one word: yes or no." Model `global.anthropic.claude-haiku-4-5-20251001-v1:0`, temperature 0, at most 5 output tokens. Each of the 360 answers was yes or no.
- OWLv2: the saved detections of decision 0035, at two thresholds. The threshold of decision 0035 is 0.236 at 0.3 m and 0.300 at 1 m. The matched threshold, 0.039 at 0.3 m and 0.068 at 1 m, is where OWLv2 says yes in frames with no object as often as Claude at that height. On all 95,703 pairs with no object it then says yes in 15.6% at 0.3 m and 11.1% at 1 m, 13.4% in all, and in 13 of the 90 sampled pairs (14.4%). "Says yes" means a box of that kind anywhere in the frame at or above the threshold. "A box on the object" also needs an overlap (IoU) of 0.5 or more with the mask box of an object of that kind.

| With the object in the frame (210 pairs) | Says yes |
|---|---|
| Claude Haiku 4.5 | 65.2% (58.6 to 71.4) |
| OWLv2, threshold of 0035 | 41.9% (35.4 to 48.7) |
| OWLv2, matched threshold | 80.0% (74.1 to 84.8) |
| OWLv2, matched threshold, box on the object | 71.9% (65.5 to 77.5) |

| With no object | Says yes |
|---|---|
| Claude Haiku 4.5, 90 pairs | 13.3% (7.8 to 21.9) |
| OWLv2, threshold of 0035, all 95,703 pairs | 0.9% |

The ranges are 95% Wilson intervals.

- By distance, from 0 to 1 m to 8 m or more, Claude said yes in 77%, 67%, 57%, 77%, 67%, 63%, and 50% of the 30 pairs of each band. OWLv2 at the matched threshold with a box on the object: 83%, 87%, 60%, 60%, 77%, 87%, and 50%.
- By the size of the object, Claude and OWLv2 at the matched threshold with a box on the object: up to 0.1 m, 3 and 5 of 8; 0.1 to 0.2 m, 25 and 20 of 42; 0.2 to 0.4 m, 67 and 77 of 102; 0.4 m or more, 42 and 49 of 58.
- The 12 yes answers of Claude in the 90 pairs with no object were for a vase (3 times), a pan, a remote control, a basketball, a soap bottle, a pillow, a pen, a wine bottle, a key chain, and a pot. I looked at the 12 frames at 640 by 360 pixels. 9 show no such thing. 3 show a thing that could be one: a glass object on a table and a white object on a dresser for "vase", and small things on a desk for "pen". So the false-yes rate of Claude is between 10.0% and 13.3%.
- Cost: 360 calls, 449,541 input tokens, US$0.4567, median 0.77 s for each call.

## Limits

- The masks track only the objects that ProcTHOR lists as small objects. A thing of the same kind that is part of another object has no mask. For example, `h0003_l02_t1_100cm.jpg` shows a bathtub faucet, and both models said yes to "faucet" although the pair counts as "no object". So some false yes answers of both models are right.
- Rendered frames are not photos of my home. The real camera, its height, and real light can change both results.
- 30 pairs in each distance band give wide intervals, about ±17 points.
- The question is about the whole frame, so a yes of Claude does not say where the object is. The search needs a position, and only OWLv2 gives one.
