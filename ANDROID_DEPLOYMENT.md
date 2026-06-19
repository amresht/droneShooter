# Android Deployment Guide

This project can be manually packaged and deployed to an Android device using [Buildozer](https://buildozer.readthedocs.io/en/latest/).

## Prerequisites

1.  **Linux Environment:** Buildozer operates natively on Linux. If you are on Windows, you will need to use WSL (Windows Subsystem for Linux) or a Linux Virtual Machine.
2.  **System Dependencies:** Buildozer requires certain system packages to compile the required components for Android. Install them by following the [Buildozer documentation](https://buildozer.readthedocs.io/en/latest/installation.html).

## Setup Instructions

1.  **Install Buildozer:**
    You can install Buildozer using pip:
    ```bash
    pip install --user --upgrade buildozer
    ```
    Alternatively, you can install the required dependencies (such as Cython, virtualenv) as indicated by Buildozer logs.

2.  **Initialize Buildozer:**
    Run the following command in the project directory where `main.py` is located to generate a `buildozer.spec` file:
    ```bash
    buildozer init
    ```

3.  **Configure buildozer.spec:**
    Open `buildozer.spec` and configure the essential settings for this game:
    *   **title** = STAR BLASTER: GROUND DEFENSE
    *   **package.name** = starblaster
    *   **package.domain** = org.yourdomain
    *   **source.dir** = .
    *   **source.include_exts** = py,png,jpg,kv,atlas,json,txt
    *   **requirements** = python3,pygame

## Building the APK

Once your `buildozer.spec` file is configured, you can build your APK using the following command:

```bash
buildozer android debug
```

*Note: The first time you run this command, Buildozer will download the Android NDK, SDK, and necessary tools. This process can take a significant amount of time depending on your internet connection.*

## Deploying to Device

1.  **Enable USB Debugging:** Ensure your Android device has Developer Options enabled and USB Debugging turned on.
2.  **Connect Device:** Connect your Android device to your computer via USB.
3.  **Deploy and Run:**
    You can build the APK, deploy it to your device, and run it all in one command:
    ```bash
    buildozer android debug deploy run
    ```
    
If you just want to install the pre-built APK manually without Buildozer deploying it, you can transfer the `.apk` file from the `bin/` directory to your device and install it directly via a File Manager.
