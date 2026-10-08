"""
Helper script to capture Playwright storageState from an existing Chrome instance.
Connects via Chrome DevTools Protocol (CDP) to a running browser where the user has
already completed login and Cloudflare verification manually.
"""

import sys
import os
import json

def capture():
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Playwright is not installed in this Python environment.")
        print("Install it or run with: /Users/abhishek/anaconda3/bin/python3 -m pip install playwright")
        return

    output_path = os.path.abspath("aiqa/sessions/storage_state.json")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    print("Connecting to Chrome on http://localhost:9222 ...")
    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://localhost:9222")
        except Exception as e:
            print(f"Error connecting over CDP: {e}")
            print("\nMake sure you started Chrome with:")
            print('/Applications/Google\\ Chrome.app/Contents/MacOS/Google\\ Chrome --remote-debugging-port=9222 --user-data-dir="/tmp/chrome_dev_test"')
            return

        contexts = browser.contexts
        if not contexts:
            print("No active browser contexts found in Chrome.")
            return

        context = contexts[0]
        # Locate the tab on godark-dex.com
        target_page = None
        for page in context.pages:
            if "godark" in page.url:
                target_page = page
                break

        if target_page:
            print(f"Found active GoDark tab: {target_page.url}")
        else:
            print(f"Active tabs: {[p.url for p in context.pages]}")
            print("Please make sure you have https://app.godark-dex.com open in that Chrome window.")

        state = context.storage_state()
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2)

        print(f"Successfully saved authenticated session store to:\n{output_path}")
        print(f"Captured {len(state.get('cookies', []))} cookies and {len(state.get('origins', []))} origin storage entries.")

if __name__ == "__main__":
    capture()
