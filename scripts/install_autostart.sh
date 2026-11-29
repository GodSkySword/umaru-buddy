#!/usr/bin/env bash
set -euo pipefail
APP_ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
CONFIG_HOME="${XDG_CONFIG_HOME:-$HOME/.config}"
DATA_HOME="${XDG_DATA_HOME:-$HOME/.local/share}"
mkdir -p "$CONFIG_HOME/autostart" "$DATA_HOME/applications"
cat > "$DATA_HOME/applications/umaru-buddy.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Umaru Buddy
Comment=Your Kubuntu desktop buddy
Exec=/usr/bin/env bash "$APP_ROOT/scripts/run.sh"
Terminal=false
Categories=Utility;
EOF
cp "$DATA_HOME/applications/umaru-buddy.desktop" "$CONFIG_HOME/autostart/umaru-buddy.desktop"
echo "Installed launcher and KDE autostart entry. Pin Umaru Buddy from the application launcher if desired."
