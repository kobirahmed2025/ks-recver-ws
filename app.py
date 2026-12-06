import os
import re
from flask import Flask, request, jsonify
from flask_cors import CORS
from playwright.sync_api import sync_playwright

app = Flask(__name__)
CORS(app)

@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "status": "online",
        "service": "WhatsApp Pairing Code API",
        "endpoint": "/api/get-pairing-code"
    })

@app.route("/api/get-pairing-code", methods=["POST"])
def get_pairing_code():
    data = request.get_json(silent=True) or {}
    raw_phone = str(data.get("phone", "")).strip()

    # Keep digits only (country code + phone number)
    clean_phone = re.sub(r"\D", "", raw_phone)

    if len(clean_phone) < 8:
        return jsonify({
            "success": False,
            "error": "Invalid phone number. Include country code without spaces."
        }), 400

    browser = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--no-sandbox",
                    "--disable-setuid-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu"
                ]
            )
            context = browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/131.0.0.0 Safari/537.36"
                ),
                viewport={"width": 1280, "height": 800},
                locale="en-US"
            )
            page = context.new_page()
            page.goto("https://web.whatsapp.com", wait_until="domcontentloaded", timeout=60000)

            # Click "Log in with phone number"
            link_btn = page.get_by_text("Log in with phone number", exact=False)
            link_btn.wait_for(state="visible", timeout=35000)
            link_btn.click()

            # Fill phone number input
            phone_input = page.locator("input[type='text'], input[type='tel']").first
            phone_input.wait_for(state="visible", timeout=15000)
            phone_input.fill("")
            phone_input.fill(f"+{clean_phone}")

            # Click Next button
            next_btn = page.get_by_role("button", name="Next")
            next_btn.wait_for(state="visible", timeout=10000)
            next_btn.click()

            # Wait for 8-character pairing code
            code_el = page.locator("[data-link-code]")
            code_el.wait_for(state="visible", timeout=25000)
            pairing_code = code_el.get_attribute("data-link-code")

            if not pairing_code:
                pairing_code = code_el.inner_text().strip()

            browser.close()
            return jsonify({
                "success": True,
                "phone": f"+{clean_phone}",
                "code": pairing_code
            })

    except Exception as exc:
        if browser:
            try:
                browser.close()
            except Exception:
                pass
        return jsonify({
            "success": False,
            "error": str(exc)
        }), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
