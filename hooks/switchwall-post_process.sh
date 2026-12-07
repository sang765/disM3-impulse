# Add this snippet INSIDE post_process() in:
#   ~/.config/quickshell/ii/scripts/colors/switchwall.sh
#
# It makes the Discord theme refresh immediately after a wallpaper change
# instead of waiting for the watcher's next poll (usually < 1s anyway).
#
# Example:
#   post_process() {
#       local screen_width="$1"
#       local screen_height="$2"
#       local wallpaper_path="$3"
#
#       handle_kde_material_you_colors &
#       "$SCRIPT_DIR/code/material-code-set-color.sh" &
#
#       <--- paste the block below here --->
#   }

# --- disM3-impulse: refresh Discord Material You colors ---------------------
if command -v disM3-impulse-update >/dev/null 2>&1; then
    disM3-impulse-update --quiet >/dev/null 2>&1 &
fi
# --- end disM3-impulse ------------------------------------------------------
