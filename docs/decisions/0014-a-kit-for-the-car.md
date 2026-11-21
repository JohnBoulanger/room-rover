# 0014 A kit for the car, and my own shell

Status: accepted. Date: 2026-11-21. Area: hardware.

## Question

Now that the AI agent is the centerpiece of the project, how much of the car do I build myself?

## Decision

I buy a robot kit. I design and print the shell. This record replaces decisions 0002 and 0007.

The kit is not chosen yet. I choose it when the Gazebo stage starts, because the kit sets the model of the car in Gazebo, and prices change. The kit must run ROS 2 and must carry a lidar and a camera.

## Options that lost

- **A chassis from separate parts, as in decision 0002.** It teaches the most about power and wiring. But each hour there is an hour that the agent and its evals do not get, and the agent is what I show to employers.
- **My own motor firmware, as in decision 0007.** The same reason. A kit comes with firmware that works.
- **No car, simulation only.** The project is a robot car. A real demo in my home is a goal, and a simulator cannot show a microphone on a moving robot or a real floor.

## What this costs

- I do not learn the power path and the motor control by building them. I learn them by study: learning pages explain how the kit gets power to the motors and how its firmware holds a speed.
- A kit fixes the frame, the motors, and often the software version. The shell must fit the kit.
- The parts list in `docs/bom.md` is no longer the plan. It stays as a record of the prices that I checked.

## How I explain it

I moved my effort to the part that matters for the jobs that I want. The car is the stage, and the agent is the act. I must still be able to explain the kit down to the motor power. The learning pages are how I get there.
