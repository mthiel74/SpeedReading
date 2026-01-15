#!/bin/bash
#
# Build script for Speed Reader macOS application
# Creates a standalone .app bundle and DMG installer
#

set -e

echo "=========================================="
echo "Speed Reader macOS Build Script"
echo "=========================================="

# Configuration
APP_NAME="SpeedReader"
VERSION="1.0.0"
DMG_NAME="${APP_NAME}-${VERSION}-macOS"

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Clean previous builds
echo ""
echo "[1/6] Cleaning previous builds..."
rm -rf build dist *.dmg

# Check for Python
echo ""
echo "[2/6] Checking Python environment..."
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is required but not found."
    exit 1
fi

# Install/upgrade build dependencies
echo ""
echo "[3/6] Installing build dependencies..."
pip3 install --upgrade pyinstaller pypdf python-docx pillow

# Generate app icon
echo ""
echo "[4/6] Generating application icon..."
python3 create_icon.py

# Build the application
echo ""
echo "[5/6] Building application with PyInstaller..."
pyinstaller SpeedReader.spec --clean --noconfirm

# Verify the app was created
if [ ! -d "dist/SpeedReader.app" ]; then
    echo "Error: Application bundle was not created."
    exit 1
fi

echo "Application bundle created: dist/SpeedReader.app"

# Create DMG
echo ""
echo "[6/6] Creating DMG installer..."

# Create a temporary directory for DMG contents
DMG_TEMP="dmg_temp"
rm -rf "$DMG_TEMP"
mkdir -p "$DMG_TEMP"

# Copy the app to the temp directory
cp -R "dist/SpeedReader.app" "$DMG_TEMP/"

# Create a symbolic link to Applications folder
ln -s /Applications "$DMG_TEMP/Applications"

# Create the DMG
hdiutil create -volname "$APP_NAME" \
    -srcfolder "$DMG_TEMP" \
    -ov -format UDZO \
    "${DMG_NAME}.dmg"

# Clean up
rm -rf "$DMG_TEMP"

echo ""
echo "=========================================="
echo "Build complete!"
echo "=========================================="
echo ""
echo "Output files:"
echo "  - Application: dist/SpeedReader.app"
echo "  - DMG Installer: ${DMG_NAME}.dmg"
echo ""
echo "To install:"
echo "  1. Open ${DMG_NAME}.dmg"
echo "  2. Drag SpeedReader to Applications"
echo ""
