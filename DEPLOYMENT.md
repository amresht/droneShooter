# Android Deployment Guide

This document outlines the manual deployment process for packaging the droneShooter game for Android using [Buildozer](https://github.com/kivy/buildozer).

## Prerequisites

You need a Linux or macOS environment. Buildozer does not currently run on Windows without WSL.
You will also need Python installed on your system.

## 1. Setup Environment

First, ensure you have the required dependencies for Buildozer installed on your system.
On Ubuntu/Debian, run:
```bash
sudo apt update
sudo apt install -y git zip unzip openjdk-17-jdk python3-pip autoconf libtool pkg-config zlib1g-dev libncurses5-dev libncursesw5-dev libtinfo5 cmake libffi-dev libssl-dev
```

## 2. Install Buildozer

Install Buildozer and Cython via pip:
```bash
pip install --user buildozer cython
```

## 3. Initialize Buildozer

Navigate to the root directory of this repository (where `main.py` is located) and initialize Buildozer:
```bash
buildozer init
```
This will generate a `buildozer.spec` file in the project directory.

## 4. Configure `buildozer.spec`

Open `buildozer.spec` and adjust the following configurations as needed:
- `title`: Star Blaster
- `package.name`: starblaster
- `package.domain`: org.test
- `source.include_exts`: py,png,jpg,kv,atlas,json
- `requirements`: python3,pygame

Ensure that `json` is added to `source.include_exts` so that `conf.json` is packaged with the app.

## 5. Build the APK

With your device disconnected (or just building for side-loading), run the following command to build the Android package:
```bash
buildozer android debug
```
Note: The first time you run this, it will take a significant amount of time as Buildozer downloads the Android SDK, NDK, and compiles Python for Android.

## 6. Install on Device

After a successful build, the generated `.apk` file will be located in the `bin/` directory.

To deploy it directly to a connected Android device (with USB debugging enabled):
```bash
buildozer android debug deploy run
```

Alternatively, you can manually copy the `.apk` from the `bin/` folder and side-load it onto your Android device.
