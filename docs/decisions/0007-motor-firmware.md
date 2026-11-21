# 0007 Which motor firmware the car uses

Status: superseded. Date: 2026-11-20. Area: firmware.

Replaced on 21 November 2026 by decision 0014: the car is a kit and uses the firmware of the kit.

## Question

Does the car get its own small motor firmware, or does it use the linorobot2 firmware as it is?

## Decision

Proposed. The car gets its own small firmware. It counts encoder pulses, runs a speed control loop, sets the motor power, and reports to the Raspberry Pi. A coding agent writes it, and I learn how each part works. The linorobot2 firmware stays as the reference and the fallback.

## Options that lost

- **Use the linorobot2 firmware unchanged.** It is the fastest way to a car that drives. But it is a larger program that covers several robot types and many parts. It is harder for me to understand and explain than a small program that does only what my car needs.

## Status

This is a proposal. I decide when the parts are on the bench, in milestone M2.

Revised on 21 November 2026: a coding agent writes the firmware, because I write no code in this project. The first version of this record said that I write it.

## Why I lean this way

The firmware is the layer where software meets physics. An interviewer can ask how the speed loop works. A small firmware has one part for each job, so I can follow it from the encoder pulse to the motor power.

I do not write the code. A coding agent writes it. My job is to understand each part and to check it with measurements on the bench.

The control logic can be plain functions with tests that run on my PC, in the same way as the rest of the project.

## The risk

It costs time before the February deadline. The limit: if the small firmware does not drive the car straight after two weeks of work, the car uses the linorobot2 firmware, and the small firmware stays as a study.
