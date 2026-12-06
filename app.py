from flask import Flask, request, jsonify
from flask_cors import CORS
from playwright.sync_api import sync_playwright
import time

app = Flask(__name__)
CORS(app)

@app.route("/api/get-pairing-code", methods=["POST"])
def get_pairing_code():
    data = request.get_json()
    phone = data.get("phone", "").strip()

    if not phone:
        return jsonify({"success": False, "error": "Phone number is required"}), 400

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
            )
            page = context.new_page()
            page.goto("https://web.whatsapp.com", timeout=60000)

            # "Log in with phone number" বাটনের জন্য অপেক্ষা ও ক্লিক
            link_btn = page.get_by_text("Log in with phone number", exact=False)
            link_btn.wait_for(timeout=30000)
            link_btn.click()

            # ফোন নম্বর ইনপুট ফিল্ড খুঁজে বের করে নম্বর বসানো
            phone_input = page.locator("input[type='text']").first
            phone_input.wait_for(timeout=15000)
            phone_input.fill(phone)

            # Next বাটনে ক্লিক
            page.get_by_text("Next", exact=True).click()

            # ৮-সংখ্যার পেয়ারিং কোড লোড হওয়ার জন্য অপেক্ষা
            code_container = page.locator("[data-link-code]")
            code_container.wait_for(timeout=20000)
            pairing_code = code_container.get_attribute("data-link-code")

            browser.close()
            return jsonify({"success": True, "code": pairing_code})

    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
