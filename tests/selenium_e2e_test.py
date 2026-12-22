"""
Smart Dine Selenium End-to-End Test Suite (Task D / Task 7)
Runs against the deployed Kubernetes URL (or any BASE_URL).
Produces:
  - Per-test real Chrome screenshots inside SCREENSHOT_DIR
  - JSON, TXT, and HTML execution reports inside REPORT_DIR
"""
import datetime
import html
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import Select, WebDriverWait


BASE_URL = os.getenv("SMOKE_BASE_URL", "http://192.168.100.25:30080").rstrip("/")
SCREENSHOT_DIR = Path(os.getenv("SELENIUM_SCREENSHOT_DIR", "selenium_screenshots"))
REPORT_DIR = Path(os.getenv("SELENIUM_REPORT_DIR", "selenium_reports"))
TIMEOUT = int(os.getenv("SELENIUM_TIMEOUT", "20"))


def build_driver():
    options = Options()
    if os.getenv("SELENIUM_HEADED", "0") != "1":
        options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1440,950")
    options.add_argument("--disable-gpu")
    return webdriver.Chrome(options=options)


def set_react_input_value(driver, element, value):
    """Safely set controlled React input value (especially date/time inputs)."""
    driver.execute_script(
        """
        const el = arguments[0];
        const val = arguments[1];
        const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;
        setter.call(el, val);
        el.dispatchEvent(new Event('input', { bubbles: true }));
        el.dispatchEvent(new Event('change', { bubbles: true }));
        """,
        element,
        value,
    )


def wait_for_text(driver, css, substring, timeout=TIMEOUT):
    WebDriverWait(driver, timeout).until(
        lambda d: any(substring in el.text for el in d.find_elements(By.CSS_SELECTOR, css))
    )


def test_01_homepage_loads(driver):
    driver.get(f"{BASE_URL}/")
    wait = WebDriverWait(driver, TIMEOUT)
    h1 = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, "h1")))
    assert "Smart Dine" in h1.text, f"Unexpected H1 text: {h1.text!r}"

    order_link = wait.until(EC.visibility_of_element_located((By.LINK_TEXT, "Order Now")))
    book_link = wait.until(EC.visibility_of_element_located((By.LINK_TEXT, "Book a Table")))
    assert order_link.get_attribute("href").endswith("/menu")
    assert book_link.get_attribute("href").endswith("/book-table")

    # Wait for featured menu cards loaded from API
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".featured-card")) >= 1)
    card_count = len(driver.find_elements(By.CSS_SELECTOR, ".featured-card"))
    shot = SCREENSHOT_DIR / "selenium_01_homepage.png"
    driver.save_screenshot(str(shot))
    return f"H1='{h1.text}', featured cards={card_count}, Order Now & Book a Table links valid", str(shot)


def test_02_menu_loads_real_api_data(driver):
    # Cross-check live API directly
    with urllib.request.urlopen(f"{BASE_URL}/api/menu/", timeout=10) as resp:
        assert resp.status == 200, f"/api/menu/ returned {resp.status}"
        api_items = json.loads(resp.read().decode("utf-8"))
    api_names = {item["name"] for item in api_items}
    assert "BBQ Chicken Pizza" in api_names and "Chicken Biryani" in api_names, (
        "Expected real PostgreSQL menu items in /api/menu/ response"
    )

    driver.get(f"{BASE_URL}/menu")
    wait = WebDriverWait(driver, TIMEOUT)
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".menu-card")) >= 10)

    count_text = driver.find_element(By.CSS_SELECTOR, ".results-count").text
    page_text = driver.find_element(By.TAG_NAME, "body").text
    # These dishes exist in PostgreSQL (migrated from SQLite), NOT in the 4-item fallback list.
    assert "BBQ Chicken Pizza" in page_text, "Real DB item 'BBQ Chicken Pizza' missing on /menu"
    assert "Chicken Biryani" in page_text, "Real DB item 'Chicken Biryani' missing on /menu"
    assert f"{len(api_items)} items found" in count_text, (
        f"UI count {count_text!r} does not match API count {len(api_items)}"
    )

    shot = SCREENSHOT_DIR / "selenium_02_menu_api_data.png"
    driver.save_screenshot(str(shot))
    return f"API returned {len(api_items)} items; UI matched '{count_text}' with real DB items", str(shot)


def test_03_menu_search_and_category_filter(driver):
    driver.get(f"{BASE_URL}/menu")
    wait = WebDriverWait(driver, TIMEOUT)
    wait.until(lambda d: len(d.find_elements(By.CSS_SELECTOR, ".menu-card")) >= 10)

    search = driver.find_element(By.CSS_SELECTOR, "input.search-input")
    search.clear()
    search.send_keys("biryani")
    wait.until(lambda d: "4 items found" in d.find_element(By.CSS_SELECTOR, ".results-count").text)
    titles = [el.text for el in driver.find_elements(By.CSS_SELECTOR, ".menu-card-title")]
    assert all("biryani" in t.lower() for t in titles), f"Unexpected filtered titles: {titles}"

    shot = SCREENSHOT_DIR / "selenium_03_menu_filter.png"
    driver.save_screenshot(str(shot))

    # Clear search and filter by category
    driver.find_element(By.CSS_SELECTOR, "button.clear-search").click()
    Select(driver.find_element(By.ID, "category-filter")).select_by_value("pizza")
    wait.until(lambda d: all(
        "pizza" in el.text.lower()
        for el in d.find_elements(By.CSS_SELECTOR, ".menu-card-category")
    ))
    pizza_count = len(driver.find_elements(By.CSS_SELECTOR, ".menu-card"))
    assert pizza_count >= 1
    return f"Search 'biryani' -> {len(titles)} items; category 'pizza' -> {pizza_count} items", str(shot)


def test_04_login_form_backend_validation(driver):
    driver.get(f"{BASE_URL}/login")
    wait = WebDriverWait(driver, TIMEOUT)
    email_el = wait.until(EC.visibility_of_element_located((By.ID, "email")))
    pass_el = driver.find_element(By.ID, "password")
    email_el.send_keys("nonexistent.selenium@example.com")
    pass_el.send_keys("WrongPass@123")
    driver.find_element(By.CSS_SELECTOR, "button.auth-btn").click()

    err_el = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".auth-error")))
    assert "No account found" in err_el.text, f"Unexpected login error text: {err_el.text!r}"

    shot = SCREENSHOT_DIR / "selenium_04_login_validation.png"
    driver.save_screenshot(str(shot))
    return f"Backend /api/auth/login/ rejected unknown user; UI showed: '{err_el.text}'", str(shot)


def test_05_reservation_form_submission(driver):
    driver.get(f"{BASE_URL}/book-table")
    wait = WebDriverWait(driver, TIMEOUT)
    table_card = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, ".table-card:not(.unavailable)")))
    table_card.click()

    modal = wait.until(EC.visibility_of_element_located((By.CSS_SELECTOR, ".reservation-modal")))
    modal.find_element(By.NAME, "name").send_keys("Selenium E2E Guest")
    modal.find_element(By.NAME, "phone").send_keys("03001234567")
    modal.find_element(By.NAME, "email").send_keys("selenium.e2e@example.com")

    future_date = (datetime.date.today() + datetime.timedelta(days=7)).isoformat()
    set_react_input_value(driver, modal.find_element(By.NAME, "date"), future_date)
    set_react_input_value(driver, modal.find_element(By.NAME, "time"), "19:30")
    Select(modal.find_element(By.NAME, "guests")).select_by_value("2")
    modal.find_element(By.NAME, "notes").send_keys("Automated Selenium test booking")

    shot = SCREENSHOT_DIR / "selenium_05_reservation_form.png"
    driver.save_screenshot(str(shot))

    modal.find_element(By.CSS_SELECTOR, "button.proceed-btn").click()
    # Select "Pay at Restaurant"
    pay_options = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".payment-option")))
    cash_opt = [o for o in pay_options if "Pay at Restaurant" in o.text][0]
    cash_opt.click()
    wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "button.confirm-btn"))).click()

    alert = wait.until(EC.alert_is_present())
    alert_text = alert.text
    alert.accept()

    assert "Reservation Confirmed" in alert_text, f"Unexpected alert text: {alert_text!r}"
    m = re.search(r"Reservation ID:\s*#(\d+)", alert_text)
    res_id = m.group(1) if m else "unknown"
    return f"Created live reservation #{res_id} for {future_date} 19:30 via /api/reservations/create/", str(shot)


TESTS = [
    ("TC01: Homepage Loads & Navigation Links", test_01_homepage_loads),
    ("TC02: Frontend-to-Backend API Real DB Data (/menu)", test_02_menu_loads_real_api_data),
    ("TC03: Menu Search & Category Filter Controls", test_03_menu_search_and_category_filter),
    ("TC04: Login Form Backend Validation (/login)", test_04_login_form_backend_validation),
    ("TC05: Reservation Form End-to-End POST (/book-table)", test_05_reservation_form_submission),
]


def write_reports(results, started_at, total_secs):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    passed = sum(1 for r in results if r["status"] == "PASS")
    failed = len(results) - passed

    payload = {
        "target_url": BASE_URL,
        "started_at": started_at,
        "duration_seconds": round(total_secs, 2),
        "total": len(results),
        "passed": passed,
        "failed": failed,
        "results": results,
    }
    (REPORT_DIR / "selenium_report.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "============================================================",
        "SMART DINE SELENIUM E2E EXECUTION REPORT (SP23-BSE-126)",
        "============================================================",
        f"Target URL : {BASE_URL}",
        f"Started At : {started_at}",
        f"Duration   : {total_secs:.2f}s",
        f"Summary    : {passed}/{len(results)} PASSED, {failed} FAILED",
        "------------------------------------------------------------",
    ]
    for r in results:
        lines.append(f"[{r['status']}] {r['name']} ({r['duration_s']:.2f}s)")
        lines.append(f"       Detail: {r['detail']}")
        if r.get("screenshot"):
            lines.append(f"       Screenshot: {r['screenshot']}")
    lines.append("============================================================")
    (REPORT_DIR / "selenium_report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    rows_html = []
    for r in results:
        badge_color = "#16a34a" if r["status"] == "PASS" else "#dc2626"
        rows_html.append(
            f"<tr>"
            f"<td>{html.escape(r['name'])}</td>"
            f"<td style='color:{badge_color};font-weight:bold'>{r['status']}</td>"
            f"<td>{r['duration_s']:.2f}s</td>"
            f"<td>{html.escape(r['detail'])}</td>"
            f"</tr>"
        )
    html_doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Smart Dine Selenium Report - SP23-BSE-126</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 28px; color: #1f2937; background: #f8fafc; }}
  h1 {{ color: #0f172a; margin-bottom: 4px; }}
  .meta {{ color: #475569; margin-bottom: 18px; }}
  .summary {{ display: inline-block; padding: 8px 14px; border-radius: 6px;
              background: {'#dcfce7' if failed == 0 else '#fee2e2'};
              color: {'#166534' if failed == 0 else '#991b1b'}; font-weight: bold; margin-bottom: 16px; }}
  table {{ width: 100%; border-collapse: collapse; background: #fff; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  th, td {{ border: 1px solid #cbd5e1; padding: 10px 12px; text-align: left; font-size: 14px; }}
  th {{ background: #1e293b; color: #fff; }}
</style></head><body>
<h1>Smart Dine — Selenium E2E Test Report</h1>
<div class="meta">Registration: SP23-BSE-126 | Target: {html.escape(BASE_URL)} | Run: {html.escape(started_at)} | Duration: {total_secs:.2f}s</div>
<div class="summary">{passed} / {len(results)} Tests Passed ({failed} Failed)</div>
<table><thead><tr><th>Test Case</th><th>Status</th><th>Time</th><th>Details</th></tr></thead>
<tbody>{''.join(rows_html)}</tbody></table>
</body></html>"""
    (REPORT_DIR / "selenium_report.html").write_text(html_doc, encoding="utf-8")


def main():
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    started_at = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    t_all = time.time()
    results = []

    print(f"Running {len(TESTS)} Selenium E2E tests against {BASE_URL}")
    print("-" * 68)
    driver = build_driver()
    try:
        for name, fn in TESTS:
            t0 = time.time()
            try:
                detail, shot = fn(driver)
                dur = time.time() - t0
                results.append({"name": name, "status": "PASS", "duration_s": round(dur, 2), "detail": detail, "screenshot": shot})
                print(f"[PASS] {name} ({dur:.2f}s)")
                print(f"       {detail}")
            except Exception as exc:
                dur = time.time() - t0
                shot = str(SCREENSHOT_DIR / f"fail_{name[:4].lower()}.png")
                try:
                    driver.save_screenshot(shot)
                except Exception:
                    shot = ""
                results.append({"name": name, "status": "FAIL", "duration_s": round(dur, 2), "detail": str(exc), "screenshot": shot})
                print(f"[FAIL] {name} ({dur:.2f}s) -> {exc}", file=sys.stderr)
    finally:
        driver.quit()

    total_secs = time.time() - t_all
    write_reports(results, started_at, total_secs)
    passed = sum(1 for r in results if r["status"] == "PASS")
    print("-" * 68)
    print(f"SUMMARY: {passed}/{len(results)} PASSED in {total_secs:.2f}s")
    print(f"Reports saved in: {REPORT_DIR.resolve()}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
