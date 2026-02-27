#!/bin/bash
echo "Installing MountMedic..."

# Clean up old attempts
sudo rm -rf /opt/MountMedic

# Create system folder
sudo mkdir -p /opt/MountMedic

# Copy app files
sudo cp mountmedic.py /opt/MountMedic/

# Fix permissions
sudo chmod 755 /opt/MountMedic
sudo chmod +x /opt/MountMedic/mountmedic.py

# Install App Launcher shortcut
mkdir -p ~/.local/share/applications
cp mountmedic.desktop ~/.local/share/applications/
update-desktop-database ~/.local/share/applications/ 2>/dev/null || true

echo "---------------------------------------------------"
echo "✅ MOUNTMEDIC IS INSTALLED! ✅"
echo "You can now search for 'MountMedic' in your App Launcher."
echo "---------------------------------------------------"
