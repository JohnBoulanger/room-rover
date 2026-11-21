# 0002 Proven parts, my own chassis

Status: superseded. Date: 2026-11-20. Area: hardware.

Replaced on 21 November 2026 by decision 0014: I buy a kit and design only the shell.

## Question

Do I buy a robot kit, build from separate parts, or design everything myself?

## Decision

I buy proven motors, a motor driver, a lidar, and a computer as separate parts. I design and print the chassis and the shell.

## Options that lost

- **A complete kit, such as a TurtleBot 4 Lite or a hobby ROS 2 car.** The TurtleBot 4 base is near the end of its supply and costs about US$1,650 or more. Hobby kits fix the frame and ship older vendor code, so I would learn and explain less.
- **Design everything, including the circuit boards.** It adds weeks and puts the February deadline at risk. A custom circuit board teaches little that I need for this project.

## Why this split

I want to understand the car down to the motor power, and I want to design the body. I do not need to design a circuit board to do either.

Separate parts keep every layer visible. I wire the battery, the converter, the motor driver, and the microcontroller myself. Each one has a datasheet that I can read.

The open linorobot2 design is my reference for the electronics. It shows a combination of parts that is known to work with ROS 2.

## What this costs

- More wiring and more ways to make a mistake than a kit.
- I must do the power budget myself: how much current each part draws, and what the battery and the converter must supply.
- No vendor support. The datasheets and the reference design are the support.
