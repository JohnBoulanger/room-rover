# 0004 A fake world first

Status: accepted. Date: 2026-11-20. Area: tooling.

Revised on 21 November 2026: the house world of decision 0012 replaces the first fake world, which had no rooms, walls, or objects. The ports stay.

## Question

How does the car software run and get tested without the car?

## Decision

The agent reaches the car only through small interfaces called ports. A fake world in plain Python implements the same ports, so the tests run on any PC in seconds.

## Options that lost

- **Test only in Gazebo, a full physics simulator.** It needs Linux and ROS, and it takes a long time to start. That is too slow to run on every change. It stays as the second level of testing.
- **Test on the real car.** There is no car yet. Tests on hardware are slow, are not repeatable, and cannot run in CI.

## The idea

A port is a small interface, for example "go to this position and tell me what happened". The agent code knows only the ports. It does not know what is behind them.

Three things can be behind a port:

1. The fake world. Plain Python, no ROS, simulated time. A drive of one minute takes microseconds.
2. Gazebo with the real ROS 2 software. Slow, but it has physics, walls, and sensors.
3. The real car.

The same agent code runs on all three. Only the adapter behind the port changes.

## What this costs

The fake world is simple. The car moves in a straight line and there are no walls. A test that passes there proves that the agent logic is right. It does not prove that the car can drive. Gazebo and the real car must prove that.

## How I explain it

It is the ports and adapters pattern. I draw a line between "what the agent wants" and "how the car does it". Everything above the line runs anywhere.
