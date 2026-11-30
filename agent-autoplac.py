import os
import smtplib
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from google import genai
from google.genai import errors
from playwright.sync_api import sync_playwright

AUTOPLAC_URLS = {
    "Autoplac - Audi A3 / różne": "[https://autoplac.pl/oferty/samochody-osobowe/audi/a3/cena-do-15-tysiecy/benzynowe?brandModelIds=45_322,247_2803,501_4929,501_4937,501_4938,501_4942,560&fuelTypes=GASOLINE,LPG&mileageTo=200000&transmissionTypes=AUTOMATIC&doors=5,4&vehicleEquipment=80](https://autoplac.pl/oferty/samochody-osobowe/audi/a3/cena-do-15-tysiecy/benzynowe?brandModelIds=45_322,247_2803,501_4929,501_4937,501_4938,501_4942,560&fuelTypes=GASOLINE,LPG&mileageTo=200000&transmissionTypes=AUTOMATIC&doors=5,4&vehicleEquipment=80)",
    "Autoplac - Honda Jazz / 2 seria": "[https://autoplac.pl/oferty/samochody-osobowe/honda/jazz/cena-do-15-tysiecy/benzynowe?brandModelIds=247_2803,501_4929,501_4937,501_4938,501_4942,560_5333,560_5339&fuelTypes=GASOLINE,LPG&mileageTo=200000&transmissionTypes=AUTOMATIC&doors=5,4&vehicleEquipment=80](https://autoplac.pl/oferty/samochody-osobowe/honda/jazz/cena-do-15-tysiecy/benzynowe?brandModelIds=247_2803,501_4929,501_4937,501_4938,501_4942,560_5333,560_5339&fuelTypes=GASOLINE,LPG&mileageTo=200000&transmissionTypes=AUTOMATIC&doors=5,4&vehicleEquipment=80)",
}

SEEN_FILE = "seen_autoplac.txt"


def get_seen_urls():
    if not os.path.exists(SEEN_FILE):
        return set()
    with open(SEEN_FILE, "r", encoding="utf-8") as f:
        return set(line.strip() for line in f if line.strip())


def save_seen_urls(urls):
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        for url in sorted(urls):
            f.write(url + "\n")


def send_email(subject, html_body):
    sender = os.environ["EMAIL_SENDER"]
    password = os.environ["EMAIL_PASSWORD"]
    receiver = os.environ["EMAIL_RECEIVER"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Agent Autoplac AI <{sender}>"
    msg["To"] = receiver

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, receiver, msg.as_string())


def extract_autoplac_cards(page):
    return page.evaluate("""
        () => {
            const results = [];
            const seen = new Set();
            const anchors = Array.from(document.querySelectorAll('a[href]'));

            for (const a of anchors) {
                const href = (a.href || '').split('#')[0].trim();
                if (!href || seen.has(href)) continue;

                const lower = href.toLowerCase();
                const isOffer =
                    lower.includes('autoplac.pl/oferta/') ||
                    (lower.includes('autoplac.pl/oferty/samochody-osobowe/') &&
                     !lower.includes('/cena-do-') &&
                     !lower.includes('/benzynowe') &&
                     !lower.includes('brandmodelids='));

                if (!isOffer) continue;

                const card = a.closest('article, li, [class*="offer"], [class*="card"], div');
                const rawText = (card ? card.innerText : a.innerText || '')
                    .replace(/\\s+/g, ' ')
                    .trim();

                if (rawText.length >= 20) {
                    seen.add(href);
                    results.push({ url: href, text: rawText.slice(0, 450) });
                }
            }
            return results;
        }
    """)


def scrape_autoplac():
    collected_data = []
    all_found_links = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="pl-PL",
            viewport={"width": 1440, "height": 900},
        )
        page = context.new_page()

        for source_name, url in AUTOPLAC_URLS.items():
            try:
                page.goto(url, timeout=45000, wait_until="domcontentloaded")
                page.wait_for_timeout(4000)

                # Czekamy na przejście ekranu pośredniego "Cierpliwości..."
                for _ in range(4):
                    if "cierpliwości" in page.title().lower():
                        page.mouse.move(400, 300)
                        page.wait_for_timeout(4000)
                    else:
                        break

                page.mouse.wheel(0, 2200)
                page.wait_for_timeout(2500)

                title = page.title()
                cards = extract_autoplac_cards(page)
                links = [c["url"] for c in cards]
                print(f"{source_name} | Tytuł: '{title[:60]}' | Ofert: {len(cards)}")
                if cards:
                    print(f"   Przykładowy link: {cards[0]['url']}")
                all_found_links.update(links)

                if cards:
                    formatted_cards = "\n".join(
                        f"- OPIS: {c['text']} | DOKŁADNY_LINK: {c['url']}"
                        for c in cards[:15]
                    )
                else:
                    body_snippet = page.inner_text("body").replace("\n", " ").strip()[:300]
                    formatted_cards = f"Brak ofert na stronie. Fragment treści: {body_snippet}"

                collected_data.append(
                    f"=== ŹRÓDŁO: {source_name} ===\n{formatted_cards}"
                )
            except Exception as e:
                print(f"Błąd pobierania {source_name}: {e}")

        browser.close()
    return all_found_links, "\n\n".join(collected_data)


def main():
    seen_urls = get_seen_urls()
    found_links, raw_content = scrape_autoplac()

    new_links = [link for link in found_links if link not in seen_urls]
    print(f"[Autoplac] Łącznie unikalnych linków: {len(found_links)}, nowych: {len(new_links)}")

    if not found_links:
        print("[Autoplac] Brak linków ofert (prawdopodobna blokada ekranem 'Cierpliwości...'). Pomijam wysyłkę maila.")
        return

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
    Jesteś doradcą motoryzacyjnym. Przygotuj przejrzysty raport z portalu Autoplac w formacie HTML (bez znaczników ```html, sam czysty kod HTML).

    KRYTERIA:
- Budżet: max 15 000 PLN lub 3500 EUR
- Skrzynia: WYŁĄCZNIE automatyczna
- Paliwo: Benzyna (lub benzyna+LPG)
- Nadwozie: 4 lub 5 drzwi, OBOWIĄZKOWO klimatyzacja
- Dopuszczalne modele: Toyota (Yaris, Auris, Corolla), Seat 1,6MPI (Altea, Ibiza, Toledo), Audi A3 1,6MPI, Honda Jazz.

    ZASADY:
1. Skup się na nowych linkach: {list(new_links)[:20]}.
2. Odrzuć auta uszkodzone, 3-drzwiowe, diesle oraz inne modele niż wymienione. Jeśli na karcie brak informacji o klimatyzacji lub liczbie drzwi, uwzględnij ofertę i zaznacz potrzebę weryfikacji.
3. Podaj do 5 najlepszych ofert (w tym po max 3 z każdego źródła Autoplac).
4. W href="..." używaj WYŁĄCZNIE wartości z DOKŁADNY_LINK.

    DANE Z AUTOPLACA:
    {raw_content[:20000]}
    """

    available_models = []
    try:
        for m in client.models.list():
            name = m.name.replace("models/", "")
            if "flash" in name and "embedding" not in name and "image" not in name and "tts" not in name:
                available_models.append(name)
    except Exception as e:
        print(f"Nie udało się pobrać listy modeli: {e}")

    candidate_models = []
    for preferred in ["gemini-3.1-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]:
        if preferred in available_models:
            candidate_models.append(preferred)
    for m in available_models:
        if m not in candidate_models:
            candidate_models.append(m)

    if not candidate_models:
        candidate_models = ["gemini-3.1-flash-lite"]

    response = None
    for model_name in candidate_models[:5]:
        for attempt in range(2):
            try:
                print(f"Próbuję modelu: {model_name} (próba {attempt + 1})...")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                break
            except errors.ClientError as e:
                print(f"Błąd klienta dla {model_name}: {e}")
                break
            except errors.ServerError as e:
                print(f"Błąd serwera (503) dla {model_name}: {e}")
                if attempt == 0:
                    time.sleep(5)
                else:
                    break
            except Exception as e:
                print(f"Błąd połączenia/modelu dla {model_name}: {e}")
                if attempt == 0:
                    time.sleep(5)
                else:
                    break
        if response is not None:
            break

    if response is None:
        raise RuntimeError("Żaden z dostępnych modeli nie odpowiedział poprawnie.")

    today = datetime.now().strftime("%d.%m.%Y")
    subject = f"🚘 Autoplac (Automat / Benzyna) - {today}"
    send_email(subject, response.text.strip())

    seen_urls.update(new_links)
    save_seen_urls(seen_urls)
    print("Raport z Autoplaca wysłany pomyślnie.")


if __name__ == "__main__":
    main()
