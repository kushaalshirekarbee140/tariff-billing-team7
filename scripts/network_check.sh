#!/bin/bash
# Basic networking checks (Ch. 6)
echo "--- IP addresses ---";  ip -brief addr
echo "--- Connectivity ---";  ping -c 3 github.com
echo "--- HTTPS to GitHub ---"; curl -sI https://github.com | head -1
echo "--- DNS ---"; getent hosts github.com
echo "--- Listening ports ---"; ss -tuln | head
