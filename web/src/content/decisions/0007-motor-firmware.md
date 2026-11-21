---
title: Who writes the motor firmware
date: 2026-11-20
status: proposed
area: firmware
question: Do I write the motor control firmware myself, or do I use the linorobot2 firmware as it is?
decision: Proposed. I write a small firmware myself. It counts encoder pulses, runs a speed control loop, sets the motor power, and reports to the Raspberry Pi. The linorobot2 firmware stays as the reference and the fallback.
alternatives:
  - option: Use the linorobot2 firmware unchanged
    rejectedBecause: It is the fastest way to a car that drives. But I could not explain the speed control loop in an interview, because I would not have built or tuned it.
---

## Status

This is a proposal. I decide when the parts are on the bench, in milestone M2.

## Why I lean this way

The firmware is the layer where software meets physics. It is small, perhaps a few hundred lines. The control logic can be plain functions that I test on my PC, in the same way as the rest of the project.

## The risk

It costs time before the February deadline. The limit: if my own firmware does not drive the car straight after two weeks of work, I switch to the linorobot2 firmware and keep my version as a study.
