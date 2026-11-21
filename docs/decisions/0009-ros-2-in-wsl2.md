# 0009 ROS 2 runs in WSL2 on my Windows PC

Status: accepted. Date: 2026-11-21. Area: tooling.

## Question

Where do the ROS 2 tools and the simulator run while I develop?

## Decision

In WSL2, which runs a real Linux kernel in a small virtual machine on Windows. Ubuntu 24.04 runs there. A script in the repository installs ROS 2 Jazzy, Gazebo, Nav2, and SLAM Toolbox from the official packages.

## Options that lost

- **Dual boot, with Ubuntu installed next to Windows.** Each switch needs a restart, and my other tools are on Windows. It stays as the fallback if the simulator does not work well in WSL2.
- **Docker Desktop with a ROS 2 container.** It adds one more layer that I must explain and debug. Simulator windows and GPU access need extra setup there.
- **ROS 2 directly on Windows.** The ROS 2 packages that I need come as Ubuntu packages. The car itself runs Ubuntu, so Linux on my PC matches the car.

## The idea

WSL2 (Windows Subsystem for Linux 2) runs a real Linux kernel inside a managed virtual machine. Programs that are built for Ubuntu run there without changes. The car runs Ubuntu 24.04, so the same packages and the same commands work on my PC and on the car.

## What I measured on my PC

I ran these checks on 21 November 2026, before the ROS 2 install.

| Check                           | Result                                                              |
| ------------------------------- | ------------------------------------------------------------------- |
| `wsl --version`                 | WSL 3.0.5, kernel 6.18.58.1                                         |
| Ubuntu release                  | 24.04.5 LTS                                                         |
| `python3 --version`             | 3.12.3, the version that ROS 2 Jazzy uses                           |
| `nvidia-smi` inside Ubuntu      | NVIDIA GeForce RTX 4070, so Linux sees the GPU                      |
| `WAYLAND_DISPLAY` and `DISPLAY` | Both set, so Linux programs can open windows on the Windows desktop |

## What I measured after the install

| Check                                                | Result                                                                                                              |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `bash scripts/verify-ros.sh`                         | Passed. A listener node received messages from a talker node.                                                     |
| Gazebo with the built-in `shapes.sdf` world          | A window opened. The simulation ran at 99.87% of real time.                                                         |
| The Nav2 demo simulation, `tb4_simulation_launch.py` | 32 nodes ran. The simulated lidar published 10.2 scans per second.                                                  |
| One drive goal 2 m ahead in that demo                | Nav2 reported success after about 5 seconds. The robot stopped 1.77 m from the start. The goal tolerance is 0.25 m. |

So the simulator works in WSL2 on my PC. Dual boot is not necessary now.

## Why a script

`scripts/setup-ros.sh` holds every install step in order. I can read each step, and I can run the same steps again on a new Linux install. The steps come from the ROS 2 Jazzy install guide. A lint tool, ShellCheck, checks the script on every run of the project checks.

## What this costs

- Files on the Windows drive are slow to reach from Linux. Microsoft recommends that files stay in the file system of the system that works on them. So the ROS 2 build folders must be in the Linux file system.
- WSL2 has its own virtual network by default. When the real car exists, my PC and the car must find each other on the home network. I expect work there.
- The simulator draws its 3D view through a translation layer for the GPU. If that is slow or unstable, the fallback is dual boot.

## How I explain it

The car runs Ubuntu. WSL2 gives me the same Ubuntu on my Windows PC with one command and no restart between tasks. The install is a script, so it is repeatable and I can read it.

## Sources

- Microsoft, "What is the Windows Subsystem for Linux?": <https://learn.microsoft.com/en-us/windows/wsl/about>
- Microsoft, "Working across Windows and Linux file systems": <https://learn.microsoft.com/en-us/windows/wsl/filesystems>
- Microsoft, "Accessing network applications with WSL": <https://learn.microsoft.com/en-us/windows/wsl/networking>
- WSLg, the part of WSL that shows Linux windows and gives OpenGL through the GPU: <https://github.com/microsoft/wslg>
- ROS 2 Jazzy install guide for Ubuntu deb packages: <https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html>
- ShellCheck: <https://www.shellcheck.net/>
