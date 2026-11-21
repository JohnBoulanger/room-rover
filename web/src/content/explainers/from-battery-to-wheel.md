---
title: From battery to wheel
updated: 2026-11-20
area: power
summary: How energy and commands travel from the battery and the Raspberry Pi to a turning wheel, and how the car measures the result.
status: draft
questions:
  - Why does the car need two voltages, and what makes each one?
  - Why can the microcontroller not drive a motor directly, and what does an H-bridge do?
  - How does PWM change the speed of a motor?
  - How does the car know how fast a wheel turns, and in which direction?
  - What does the PID loop do, and what happens without it?
  - How does one velocity command become two wheel speeds?
  - Why does odometry drift, and what corrects it?
---

This is a draft. I wrote it before the parts arrived. The values are typical, not measured. I will correct it on the bench.

## Two paths meet at the motor driver

Energy comes from the battery. Commands come from the Raspberry Pi. They meet at the motor driver.

```text
battery -> switch, fuse -+-> motor driver -> motors
                         +-> 5 V converter -> Raspberry Pi

Raspberry Pi -> lidar, camera, microcontroller   (USB)
Raspberry Pi -> microcontroller -> motor driver  (commands)
encoders -> microcontroller -> Raspberry Pi      (measurements)
```

## Power

- The battery is a 12 V pack. A switch and a fuse come first. The fuse protects the wires if something shorts.
- The motors use the battery voltage. A motor can draw several amps when it starts or stalls.
- The Raspberry Pi 5 needs 5 V at up to 5 A. A buck converter makes the 5 V from the 12 V.
- A buck converter switches its input on and off very fast. An inductor and a capacitor smooth the result into a lower, steady voltage. Little energy is lost as heat. A linear regulator would turn the 7 V difference into heat.
- All parts share one ground. A signal is a voltage measured against ground. Without a common ground, one part cannot read the signal of another.

## Why the microcontroller cannot drive a motor

A microcontroller pin gives 3.3 V and a few milliamps. A motor needs 12 V and amps. The motor driver is the power stage between them.

Inside the driver is an H-bridge: four transistor switches around the motor. When one diagonal pair closes, current flows through the motor in one direction. When the other pair closes, the current reverses and so does the motor.

## Speed: PWM

The driver does not lower the voltage. It switches the full voltage on and off thousands of times per second. This is pulse-width modulation (PWM). The duty cycle is the share of the time that the voltage is on.

The motor winding and the weight of the rotor smooth the pulses. At a 50% duty cycle, a 12 V motor behaves about as if it had 6 V.

## Measurement: the encoder

A typical encoder has a small magnet disc on the motor shaft and two Hall sensors. Each sensor gives a square wave when the shaft turns. The two waves are a quarter of a cycle apart. This is called quadrature.

- The order of the edges gives the direction.
- The number of edges gives the distance turned.
- Edges per wheel turn = edges per motor turn x gear ratio.

## The speed loop: PID

The same duty cycle does not give the same speed. The floor, the load, the battery level, and small differences between two motors all change it. Without correction, the car does not drive straight.

So the microcontroller measures the wheel speed many times per second, compares it with the target, and changes the duty cycle.

- P reacts to the error now.
- I adds up past error and removes a constant offset.
- D reacts to how fast the error changes and reduces overshoot.

## From one command to two wheels

The navigation software sends one velocity command: a forward speed `v` in metres per second and a turn rate `w` in radians per second. A car with two driven wheels turns by running them at different speeds.

```text
left wheel speed  = v - w * L / 2
right wheel speed = v + w * L / 2      (L = distance between the wheels)
```

Wheel speed divided by wheel radius gives the rotation speed. That is the target of the PID loop for that wheel.

## Back up the stack: odometry

The encoder counts tell how far each wheel rolled. From the two distances, the car estimates its position and heading. This is odometry.

Each small error stays in the estimate: a wheel slips, or the measured wheel size is a little wrong. So the estimate drifts. The lidar corrects it by matching what it sees with the map.
