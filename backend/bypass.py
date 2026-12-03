import os
import time
from urllib.parse import urlparse
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

TOMBOL_TEKS = [
    "open", "next", "continue", "go to link", "get link",
    "lanjut", "buka", "klik di sini", "click here", "proceed"
]

def buat_driver():
    options = uc.ChromeOptions()
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--disable-gpu")
    options.add_argument("--window-size=1366,768")
    chromium_path = os.environ.get("CHROME_BINARY", "/usr/bin/chromium")
    driver_path = os.environ.get("CHROMEDRIVER_PATH", "/usr/bin/chromedriver")
    options.binary_location = chromium_path
    driver = uc.Chrome(
        options=options,
        driver_executable_path=driver_path,
        headless=False,
        use_subprocess=True,
    )
    return driver

def cari_dan_klik_tombol(driver, wait, timeout=5, log=None):
    for teks in TOMBOL_TEKS:
        xpath = (
            f"//*[self::button or self::a or self::div or self::span]"
            f"[contains(translate(normalize-space(text()), "
            f"'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), '{teks}')]"
        )
        try:
            elemen = WebDriverWait(driver, timeout).until(
                EC.element_to_be_clickable((By.XPATH, xpath))
            )
            driver.execute_script("arguments[0].scrollIntoView({block:'center'});", elemen)
            time.sleep(0.5)
            elemen.click()
            if log is not None:
                log.append(f"Mengklik tombol: '{teks}'")
            return True
        except (TimeoutException, NoSuchElementException, Exception):
            continue
    return False

def tangani_popup(driver):
    jendela_utama = driver.current_window_handle
    for handle in driver.window_handles:
        if handle != jendela_utama:
            driver.switch_to.window(handle)
            driver.close()
    driver.switch_to.window(jendela_utama)

def ekstrak_url_akhir(driver, wait):
    try:
        elemen = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located(
                (By.XPATH, "//a[contains(translate(text(), 'OPENLINK', 'openlink'), 'open link')]")
            )
        )
        href = elemen.get_attribute("href")
        if href and href.startswith("http"):
            return href
    except TimeoutException:
        pass
    semua_tautan = driver.find_elements(By.TAG_NAME, "a")
    kandidat = []
    for a in semua_tautan:
        href = a.get_attribute("href")
        if href and href.startswith("http") and "sfl.gl" not in href:
            kandidat.append(href)
    if kandidat:
        return kandidat[-1]
    return driver.current_url

def bypass_sfl(url_sfl: str, maks_langkah: int = 8):
    log = []
    driver = buat_driver()
    wait = WebDriverWait(driver, 15)
    try:
        log.append(f"Membuka: {url_sfl}")
        driver.get(url_sfl)
        time.sleep(3)
        for langkah in range(1, maks_langkah + 1):
            log.append(f"Langkah {langkah}")
            tangani_popup(driver)
            parsed = urlparse(driver.current_url)
            if "sfl.gl" not in parsed.netloc:
                log.append("Sudah keluar dari domain shortener")
                return {"status": "success", "final_url": driver.current_url, "log": log}
            diklik = cari_dan_klik_tombol(driver, wait, timeout=4, log=log)
            if not diklik:
                log.append("Tidak ada tombol terklik, menunggu 3 detik")
                time.sleep(3)
                if not cari_dan_klik_tombol(driver, wait, timeout=2, log=log):
                    log.append("Tidak ada tombol cocok, mencoba ekstrak URL akhir")
                    break
            time.sleep(2)
            tangani_popup(driver)
        final_url = ekstrak_url_akhir(driver, wait)
        log.append(f"URL tujuan akhir: {final_url}")
        return {"status": "success", "final_url": final_url, "log": log}
    except Exception as e:
        log.append(f"Error: {str(e)}")
        return {"status": "error", "final_url": None, "log": log}
    finally:
        driver.quit()
