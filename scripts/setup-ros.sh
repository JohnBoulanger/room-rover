#!/usr/bin/env bash
# Installs ROS 2 Jazzy, Gazebo, Nav2, and SLAM Toolbox on Ubuntu 24.04.
# Run as root: sudo bash scripts/setup-ros.sh
# The steps follow the ROS 2 Jazzy guide "Ubuntu (deb packages)".
set -euo pipefail

ROS_DISTRO=jazzy
NEEDED_CODENAME=noble

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run this script as root: sudo bash scripts/setup-ros.sh" >&2
  exit 1
fi

# shellcheck source=/dev/null
source /etc/os-release
if [[ "${VERSION_CODENAME}" != "${NEEDED_CODENAME}" ]]; then
  echo "ROS 2 ${ROS_DISTRO} needs Ubuntu 24.04 (${NEEDED_CODENAME}). This is ${PRETTY_NAME}." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

echo "== 1/5 Set a UTF-8 locale"
apt-get update
apt-get install -y locales
locale-gen en_US en_US.UTF-8
update-locale LC_ALL=en_US.UTF-8 LANG=en_US.UTF-8
export LANG=en_US.UTF-8

echo "== 2/5 Turn on the Ubuntu universe repository"
apt-get install -y software-properties-common curl
add-apt-repository -y universe

echo "== 3/5 Add the ROS 2 package source"
releases=https://github.com/ros-infrastructure/ros-apt-source/releases
version="$(curl -fsSL -o /dev/null -w '%{url_effective}' "${releases}/latest" | awk -F/ '{print $NF}')"
curl -fsSL -o /tmp/ros2-apt-source.deb \
  "${releases}/download/${version}/ros2-apt-source_${version}.${VERSION_CODENAME}_all.deb"
dpkg -i /tmp/ros2-apt-source.deb

echo "== 4/5 Bring Ubuntu up to date"
apt-get update
apt-get upgrade -y

echo "== 5/5 Install ROS 2, the simulator, and navigation"
apt-get install -y \
  ros-dev-tools \
  "ros-${ROS_DISTRO}-desktop" \
  "ros-${ROS_DISTRO}-ros-gz" \
  "ros-${ROS_DISTRO}-navigation2" \
  "ros-${ROS_DISTRO}-nav2-bringup" \
  "ros-${ROS_DISTRO}-slam-toolbox"

echo "Done. In each new terminal, run: source /opt/ros/${ROS_DISTRO}/setup.bash"
