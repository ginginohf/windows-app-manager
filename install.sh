#!/bin/sh
set -eu
cd "$(dirname "$0")"
./build.sh
sudo apt install ./dist/windows-app-manager_1.0.1_amd64.deb
