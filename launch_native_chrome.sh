#!/usr/bin/env bash
# ==============================================================================
# Helper to launch official Google Chrome with remote debugging on port 9222.
# This bypasses all Playwright automation detection because Chrome is launched
# natively as a macOS user application.
# ==============================================================================

PORT=9222
PROFILE_DIR="$HOME/.aiqa_chrome_profile"
TARGET_URL="https://app.godark-dex.com/"

echo "================================================================================"
echo " Launching Native Google Chrome with Remote Debugging (Port $PORT)"
echo " Profile Path: $PROFILE_DIR"
echo " Target URL:   $TARGET_URL"
echo "================================================================================"

# Ensure directory exists
mkdir -p "$PROFILE_DIR"

# Clean up any stale Chrome debugging process on port 9222
EXISTING_PID=$(lsof -ti :$PORT 2>/dev/null || true)
if [ -n "$EXISTING_PID" ]; then
    echo "Found existing process on port $PORT (PID: $EXISTING_PID). Cleaning up..."
    kill -9 $EXISTING_PID 2>/dev/null || true
    sleep 1
fi

# Launch new instance of official Google Chrome
open -na "Google Chrome" --args \
  --remote-debugging-port=$PORT \
  --user-data-dir="$PROFILE_DIR" \
  "$TARGET_URL"

echo ""
echo "✔ Chrome is launching now in a separate window!"
echo ""
echo "Next Steps:"
echo " 1. Switch to the newly opened Chrome window."
echo " 2. Complete Cloudflare Turnstile ('Verify you are human') & log in."
echo " 3. In your terminal, test the live interaction via CDP:"
echo "    /Users/abhishek/anaconda3/bin/python3 test_cdp_live_interaction.py"
echo "================================================================================"
