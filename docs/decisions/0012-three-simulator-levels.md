# 0012 Three simulator levels that share one house

Status: accepted. Date: 2026-11-21. Area: tooling.

## Question

Where does the search agent run, and where is it measured, before the real car exists?

## Decision

Three levels, built in this order. Each level answers a different question.

1. **House world.** A plain Python program on the ProcTHOR-10K house data, with a 2D replay in the browser. It answers "does the agent decide well?" It is designed to run hundreds of searches with no simulator program and no GPU. It is not built yet.
2. **Rendered 3D.** The same houses in the AI2-THOR simulator, with a first-person camera. It answers "does perception work on images?" A real object detector and a Claude image check run here.
3. **Gazebo with Nav2.** The simulated car with the real navigation software. It answers "will this drive on hardware?"

The house world replaces the first fake world of decision 0004. The ports of decision 0004 stay: the agent code does not know which level is behind them.

## Options that lost

- **Habitat with the HM3D house scans.** It is the benchmark that most object search papers use, so my numbers could stand next to published numbers. It has no official Windows support. The scans need a sign-up and have a licence for non-commercial academic use. The setup cost is high and the agent would not be better for it.
- **Only Gazebo.** It is installed, but it runs in real time. A drive of one minute takes one minute, so an eval of hundreds of searches takes hours. It also has no set of household objects in realistic places.
- **Only the rendered 3D simulator.** It gave 15.5 steps per second on my PC. That is too slow for the first eval loop, where I change the agent and measure it again many times each day.
- **Strands Labs Robots Sim.** It controls robot arms with learned policies. It is not built for a search of a home.

## What I measured

All on 21 November 2026, on my Windows PC with an RTX 4070, in Ubuntu 24.04 on WSL2.

| Check | Result |
| --- | --- |
| Download of `val.jsonl.gz` from the ProcTHOR-10K repository | 5.1 MB. It holds 1,000 houses. |
| The first 200 houses, read with plain Python and no simulator | 1 to 10 rooms for each house. 93 object types. 14,058 objects. |
| Fields of one house record | `rooms` with a floor polygon and a room type, `objects` with a position and child objects, `doors` that name the two rooms they join, `walls`, `windows`. |
| AI2-THOR 5.0.0 with one ProcTHOR house of 7 rooms, default settings | It ran. The renderer was `llvmpipe`, which draws on the CPU. 1.4 steps per second. |
| The same run with `GALLIUM_DRIVER=d3d12` and `MESA_D3D12_DEFAULT_ADAPTER_NAME=NVIDIA` | The renderer was `D3D12 (NVIDIA GeForce RTX 4070)`. 15.5 steps per second at 640 by 480 pixels, with the colour image, the depth image, and the object masks. Start time 10.4 seconds. |
| Positions that the simulated agent can reach in that house | 1,083 on a grid of 0.25 m. |
| Disk use of the test | 1.0 GB in `~/.ai2thor` and 314 MB in the `uv` cache. The download was 769 MB. |
| Vulkan driver for the NVIDIA card in WSL2 | Not present. The headless mode of AI2-THOR needs Vulkan, so level 2 uses the window mode with OpenGL. |

![The first camera frame from AI2-THOR: a dining table with chairs in a ProcTHOR house](../images/ai2thor-first-frame.png)

## What this costs

- Three adapters behind the same ports, one for each level.
- The house world has no images. Its "look" result is a model of a detector, with error rates that I set by hand. Level 2 must measure the real error rates, and then I correct the house world.
- The last AI2-THOR release on PyPI is 5.0.0 from December 2022, and the last commit in its repository is from May 2025. If it stops working, level 2 is at risk.
- The `visible` flag of AI2-THOR is true only for objects within 1.5 m by default. In the test frame the table and the chairs were in view, but the flag named only the counter and the floor. Perception at level 2 must use the image.

## How I explain it

Each level is slower and closer to the real car than the one before. I test the decisions where a test is fast, the camera where images exist, and the driving where the navigation software runs. One house runs at levels 1 and 2, so I can measure how far the simple level is from the detailed one.

## Sources

- ProcTHOR-10K houses, Apache-2.0 licence: <https://github.com/allenai/procthor-10k>
- AI2-THOR, Apache-2.0 licence: <https://github.com/allenai/ai2thor> and <https://ai2thor.allenai.org/ithor/documentation/>
- Habitat datasets and the HM3D licence: <https://github.com/facebookresearch/habitat-sim/blob/main/DATASETS.md> and <https://github.com/facebookresearch/habitat-matterport3d-dataset>
- Strands Labs Robots Sim: <https://strandsagents.com/docs/labs/robots-sim/>
