#!/usr/bin/env bash
# Proves that the ROS 2 install works. Run as a normal user: bash scripts/verify-ros.sh
# It prints the versions, finds the installed packages, and passes one message stream
# from a talker node to a listener node.
# The ROS 2 setup file reads unset variables, so this script does not use "set -u".
set -eo pipefail

# shellcheck source=/dev/null
source /opt/ros/jazzy/setup.bash

echo "== Versions"
echo "ROS 2 distribution: ${ROS_DISTRO}"
gazebo_version="$(gz sim --versions | head -n 1)"
echo "Gazebo: ${gazebo_version}"

echo "== Packages"
for package in rviz2 ros_gz_sim nav2_bringup slam_toolbox; do
  package_prefix="$(ros2 pkg prefix "${package}")"
  echo "${package}: ${package_prefix}"
done

echo "== Talker and listener"
heard="$(mktemp)"
trap 'rm -f "${heard}"' EXIT
timeout 12 ros2 run demo_nodes_cpp talker >/dev/null 2>&1 &
timeout 10 ros2 run demo_nodes_py listener >"${heard}" 2>&1 || true
wait || true
if ! grep -m 3 "I heard" "${heard}"; then
  echo "No message arrived from the talker in 10 seconds." >&2
  exit 1
fi

echo "ROS 2 works: the listener received messages from the talker."
