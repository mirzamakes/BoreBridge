<p align="center">
  <img src="BoreBridge/resources/64x64.png" width="100" alt="BoreBridge Logo">
</p>

<h1 align="center">BoreBridge</h1>

<p align="center">
  Cleaner bores. Less support material. Better prints.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Version-0.1.0-blue">
  <img src="https://img.shields.io/badge/Autodesk-Fusion-orange">
  <img src="https://img.shields.io/badge/Language-Python-yellow">
  <img src="https://img.shields.io/badge/Designed_for-3D_Printing-green">
</p>


# BoreBridge
A lightweight plugin for Autodesk Fusion that lets you quickly and easily create bridges for unsupported bore holes, removing the need for support material and leading to cleaner 3D prints

Created using LLMs and AI technology

Feature suggestions welcome! 

## About BoreBridge

BoreBridge is a lightweight add-in for Autodesk Fusion that lets you quickly and easily create bridges for unsupported bore holes, removing the need for support material and leading to cleaner 3D prints.

## Installation

BoreBridge runs directly within Autodesk Fusion and requires no additional software or dependencies.

### Step 1 — Download BoreBridge

Visit the [Releases page](https://github.com/mirzamakes/BoreBridge/releases/latest) and download the latest version of BoreBridge.

Extract the ZIP file to a permanent location on your computer.

Make sure the extracted BoreBridge folder contains the following:

- `BoreBridge.py`
- `BoreBridge.manifest`
- `resources` folder

### Step 2 — Add BoreBridge to Fusion

1. Open Autodesk Fusion.
2. Navigate to the **Design** workspace.
3. Open the **Utilities** tab.
4. Click **Scripts and Add-Ins**.
5. Select the **Add-Ins** tab.
6. Click the green **+** button or the option to add an existing add-in.
7. Navigate to and select the extracted **BoreBridge** folder.

### Step 3 — Run BoreBridge

1. Select **BoreBridge** from the list of add-ins.
2. Click **Run**.
3. Optionally enable **Run on Startup** to automatically load BoreBridge whenever Fusion is launched.

BoreBridge is now installed and ready to use.

### Updating BoreBridge

To update to a newer version:

1. Stop BoreBridge from the Scripts and Add-Ins menu.
2. Download and extract the latest release.
3. Replace the existing BoreBridge files with the updated files.
4. Run the add-in again.

## Requirements

- Autodesk Fusion
- An active design containing suitable bore geometry
- Your intended 3D printing layer height


## How it works

### Step 1 — Open your model

Open your model in Autodesk Fusion and identify the bore faces that require bridging.

<p align="center">
  <img src="docs/1.png" width="100%">
</p>

### Step 2 — Select and configure

Launch BoreBridge and select the bore faces you want to bridge. You can select faces manually or let the add-in scan your model and automatically detect suitable faces.

Set your intended printing layer height and optionally enable Live Preview to visualise the bridging geometry before applying it.

<p align="center">
  <img src="docs/2.png" width="100%">
</p>

### Step 3 — Generate bridges

Confirm your selection and let BoreBridge do the work. The add-in will automatically generate the bridging geometry and report how many faces have been successfully bridged.

<p align="center">
  <img src="docs/3.png" width="100%">
</p>

### Step 4 — Enjoy cleaner prints

Your model is now ready to export and slice. Enjoy cleaner bore holes, less wasted material and no unnecessary support removal from the bridged bores.

<p align="center">
  <img src="docs/4.png" width="100%">
</p>

## Download

[Download the latest release of BoreBridge](https://github.com/mirzamakes/BoreBridge/releases/latest)

