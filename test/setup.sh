#!/bin/bash
# Prepares an empty Ubuntu 24.04 machine: packages, Blood, and git 2.47.3 with its tests.
set -eu
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq clang lld musl-dev build-essential zlib1g-dev libssl-dev libcurl4-openssl-dev libexpat1-dev libpcre2-dev gettext strace hyperfine perl python3 bc apache2 libapache2-mod-fcgid gnupg > /dev/null
mkdir -p ~/dl ~/src
[ -x ~/.blood/bin/blood ] || { curl -fsSL https://github.com/anomalyco/blood/raw/HEAD/tools/install/install.sh -o ~/dl/install-blood.sh && sh ~/dl/install-blood.sh; }
[ -d ~/src/git-2.47.3 ] || git clone -q --depth 1 --branch v2.47.3 https://github.com/git/git ~/src/git-2.47.3
cd ~/src/git-2.47.3 && printf 'prefix=/opt/git-2.47.3\nNO_TCLTK=1\nUSE_LIBPCRE2=1\nCFLAGS=-O2\n' > config.mak && make -j"$(nproc)" all > /dev/null && sudo make install > /dev/null
/opt/git-2.47.3/bin/git --version; ~/.blood/bin/blood --version
