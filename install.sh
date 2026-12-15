#!/bin/sh
set -eu
cd "$(dirname "$0")"
./build.sh
sudo apt install ./dist/windows-app-manager_1.1.0_amd64.deb
