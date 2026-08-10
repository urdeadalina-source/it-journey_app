#!/usr/bin/env bash
set -euo pipefail

echo "== IT Journey home-server preflight =="
echo

echo "-- Host --"
hostnamectl 2>/dev/null || uname -a
echo

echo "-- Storage --"
df -h /
echo

echo "-- Memory --"
free -h 2>/dev/null || true
echo

echo "-- Docker --"
if command -v docker >/dev/null 2>&1; then
  docker --version
  docker compose version || true
else
  echo "Docker is not installed."
fi
echo

echo "-- Listening services --"
ss -tulpn 2>/dev/null || true
echo

echo "-- Firewall --"
if command -v ufw >/dev/null 2>&1; then
  ufw status verbose
else
  echo "UFW is not installed."
fi
echo

echo "-- Network --"
hostname -I
echo
echo "This script only reports server state. Do not open router ports yet."
