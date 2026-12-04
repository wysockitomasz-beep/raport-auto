import os
import random
import re
import smtplib
import time
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from google import genai
from google.genai import errors
from playwright.sync_api import sync_playwright

SEARCH_URLS = {
    "Otomoto - Toyota": "[https://www.otomoto.pl/osobowe/toyota/auris--corolla--yaris?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=toyota%7Cauris&search%5Bmake_model_generation%5D%5B1%5D=toyota%7Ccorolla&search%5Bmake_model_generation%5D%5B2%5D=toyota%7Cyaris&search%5Border%5D=created_at_first%3Adesc&search%5Badvanced_search_expanded%5D=true](https://www.otomoto.pl/osobowe/toyota/auris--corolla--yaris?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=toyota%7Cauris&search%5Bmake_model_generation%5D%5B1%5D=toyota%7Ccorolla&search%5Bmake_model_generation%5D%5B2%5D=toyota%7Cyaris&search%5Border%5D=created_at_first%3Adesc&search%5Badvanced_search_expanded%5D=true)",
    "Otomoto - Seat": "[https://www.otomoto.pl/osobowe/seat/altea--ibiza--leon--toledo?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Afrom%5D=1500&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=seat%7Caltea&search%5Bmake_model_generation%5D%5B1%5D=seat%7Cibiza&search%5Bmake_model_generation%5D%5B2%5D=seat%7Cleon&search%5Bmake_model_generation%5D%5B3%5D=seat%7Ctoledo&search%5Border%5D=created_at_first%3Adesc&search%5Badvanced_search_expanded%5D=true](https://www.otomoto.pl/osobowe/seat/altea--ibiza--leon--toledo?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Afrom%5D=1500&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=seat%7Caltea&search%5Bmake_model_generation%5D%5B1%5D=seat%7Cibiza&search%5Bmake_model_generation%5D%5B2%5D=seat%7Cleon&search%5Bmake_model_generation%5D%5B3%5D=seat%7Ctoledo&search%5Border%5D=created_at_first%3Adesc&search%5Badvanced_search_expanded%5D=true)",
    "Otomoto - Audi A3": "[https://www.otomoto.pl/osobowe/audi/a3-sportback--a4-avant?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Afrom%5D=1500&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=audi%7Ca3-sportback&search%5Bmake_model_generation%5D%5B1%5D=audi%7Ca4-avant&search%5Border%5D=created_at_first%3Adesc&search%5Badvanced_search_expanded%5D=true](https://www.otomoto.pl/osobowe/audi/a3-sportback--a4-avant?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Afrom%5D=1500&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=audi%7Ca3-sportback&search%5Bmake_model_generation%5D%5B1%5D=audi%7Ca4-avant&search%5Border%5D=created_at_first%3Adesc&search%5Badvanced_search_expanded%5D=true)",
    "Otomoto - Honda Jazz": "[https://www.otomoto.pl/osobowe/dacia--honda/jogger--sandero--sandero-stepway--jazz?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Afrom%5D=1500&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=dacia%7Cjogger&search%5Bmake_model_generation%5D%5B1%5D=dacia%7Csandero&search%5Bmake_model_generation%5D%5B2%5D=dacia%7Csandero-stepway&search%5Bmake_model_generation%5D%5B3%5D=honda%7Cjazz&search%5Badvanced_search_expanded%5D=true](https://www.otomoto.pl/osobowe/dacia--honda/jogger--sandero--sandero-stepway--jazz?search%5Bfilter_enum_damaged%5D=0&search%5Bfilter_enum_fuel_type%5D%5B0%5D=petrol&search%5Bfilter_enum_fuel_type%5D%5B1%5D=petrol-lpg&search%5Bfilter_enum_gearbox%5D=automatic&search%5Bfilter_float_engine_capacity%3Afrom%5D=1500&search%5Bfilter_float_engine_capacity%3Ato%5D=1600&search%5Bfilter_float_price%3Ato%5D=15000&search%5Bmake_model_generation%5D%5B0%5D=dacia%7Cjogger&search%5Bmake_model_generation%5D%5B1%5D=dacia%7Csandero&search%5Bmake_model_generation%5D%5B2%5D=dacia%7Csandero-stepway&search%5Bmake_model_generation%5D%5B3%5D=honda%7Cjazz&search%5Badvanced_search_expanded%5D=true)",
    "AutoScout24 - Europa": "[https://www.autoscout24.pl/lst/ft_benzyna/tr_automatyczna/pr_4000?cat=ma9mo1624%2Cma31mo16490%2Cma64mo18427%2Cma64mo2006%2Cma64mo15869%2Cma64mo2010%2Cma70mo18992%2Cma70mo2052%2Cma70mo15663&eq=30%2C5&cy=D%2CA%2CB%2CE%2CF%2CI%2CL%2CNL&damaged_listing=exclude&desc=0&kmto=200000&powertype=kw&sort=standard&ustate=N%2CU&atype=C&search_id=1r3vijjjkzo&source=detailsearch](https://www.autoscout24.pl/lst/ft_benzyna/tr_automatyczna/pr_4000?cat=ma9mo1624%2Cma31mo16490%2Cma64mo18427%2Cma64mo2006%2Cma64mo15869%2Cma64mo2010%2Cma70mo18992%2Cma70mo2052%2Cma70mo15663&eq=30%2C5&cy=D%2CA%2CB%2CE%2CF%2CI%2CL%2CNL&damaged_listing=exclude&desc=0&kmto=200000&powertype=kw&sort=standard&ustate=N%2CU&atype=C&search_id=1r3vijjjkzo&source=detailsearch)",
}

SEEN_FILE = "seen.txt"

CANDIDATE_MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-3.5-flash",
    "gemini-3.1-flash-lite",
    "gemini-3.8-flash",
]

def get_seen_urls() -> set[str]:
    if not os.path.exists(SEEN_FILE):
        return set()
    with open(SEEN_FILE, "r", encoding="utf-8") as f:
        return {line.strip() for line in f if line.strip()}


def save_seen_urls(urls: set[str]) -> None:
    tmp_file = f"{SEEN_FILE}.tmp"
    with open(tmp_file, "w", encoding="utf-8") as f:
        for url in sorted(urls):
            f.write(url + "\n")
    os.replace(tmp_file, SEEN_FILE)


def send_email(subject: str, html_body: str) -> None:
    sender = os.environ["EMAIL_SENDER"]
    password = os.environ["EMAIL_PASSWORD"]
    receiver = os.environ["EMAIL_RECEIVER"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"Agent Samochodowy AI <{sender}>"
    msg["To"] = receiver

    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(sender, password)
        server.sendmail(sender, receiver, msg.as_string())


def extract_cards_from_page(page):
    return page.evaluate("""
        () => {
            const results = [];
            const seen = new Set();

            const containers = Array.from(
                document.querySelectorAll('article, [data-testid*="listing"], [data-cy*="listing"], li')
            );

            for (const el of containers) {
                const links = Array.from(el.querySelectorAll('a[href]'));
                const offerLink = links.find(a =>
                    /(\\/oferta\\/|\\/ogloszenie\\/|autoscout24\\.(pl|com|de)\\/oferta)/i.test(a.href || '')
                );
                if (!offerLink) continue;

                const href = offerLink.href.split('#')[0].split('?')[0].trim();
                if (!href || seen.has(href)) continue;

                const rawText = (el.innerText || '').replace(/\\s+/g, ' ').trim();
                if (rawText.length >= 25) {
                    seen.add(href);
                    results.push({ url: href, text: rawText.slice(0, 450) });
                }
            }

            return results;
        }
    """)


def scrape_listings():
    collected_data = []
    all_found_links = set()

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            locale="pl-PL",
            viewport={"width": 1366, "height": 768},
        )
        page = context.new_page()

        for source_name, url in SEARCH_URLS.items():
            try:
                page.goto(url, timeout=45000, wait_until="domcontentloaded")
                page.wait_for_timeout(5000)
                page.mouse.wheel(0, 2000)
                page.wait_for_timeout(2000)

                title = page.title()
                cards = extract_cards_from_page(page)
                links = [c["url"] for c in cards]
                print(f"{source_name} | Tytuł: '{title[:50]}' | Ofert: {len(cards)}")
                if cards:
                    print(f"   Przykładowy link: {cards[0]['url']}")
                all_found_links.update(links)

                if cards:
                    formatted_cards = "\n".join(
                        f"- OPIS: {c['text']} | DOKŁADNY_LINK: {c['url']}"
                        for c in cards[:15]
                    )
                else:
                    formatted_cards = "Brak bezpośrednich linków do pojedynczych ofert na stronie."

                collected_data.append(
                    f"=== ŹRÓDŁO: {source_name} ===\n{formatted_cards}"
                )
            except Exception as e:
                print(f"Błąd pobierania {source_name}: {e}")
                collected_data.append(
                    f"=== ŹRÓDŁO: {source_name} ===\nBłąd pobierania danych ze źródła."
                )

        browser.close()

    return all_found_links, "\n\n".join(collected_data)


def clean_html_response(text: str) -> str:
    cleaned = text.strip()
    cleaned = re.sub(r"^```(?:html)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def generate_report_with_retry(client: genai.Client, prompt: str) -> str:
    max_attempts_per_model = 3

    for model_name in CANDIDATE_MODELS:
        for attempt in range(max_attempts_per_model):
            try:
                print(f"Próbuję modelu: {model_name} (próba {attempt + 1}/{max_attempts_per_model})...")
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response and response.text and response.text.strip():
                    return clean_html_response(response.text)
                print(f"Pusta odpowiedź z modelu {model_name}.")
            except errors.ClientError as e:
                print(f"Błąd klienta dla {model_name}: {e}")
                # 404 / 400 / 403 dla danego modelu nie poprawi się w kolejnej próbie tego samego modelu
                break
            except errors.ServerError as e:
                wait_time = (2 ** attempt) * 3 + random.uniform(0.5, 2.0)
                print(f"Błąd serwera (503/5xx) dla {model_name}: {e}. Czekam {wait_time:.1f}s...")
                if attempt < max_attempts_per_model - 1:
                    time.sleep(wait_time)
            except Exception as e:
                wait_time = (2 ** attempt) * 2 + random.uniform(0.5, 1.5)
                print(f"Błąd połączenia/modelu dla {model_name}: {e}. Czekam {wait_time:.1f}s...")
                if attempt < max_attempts_per_model - 1:
                    time.sleep(wait_time)

    raise RuntimeError("Żaden z dostępnych modeli nie odpowiedział poprawnie.")


def main():
    seen_urls = get_seen_urls()
    found_links, raw_content = scrape_listings()

    new_links = sorted(link for link in found_links if link not in seen_urls)
    print(f"Łącznie unikalnych linków: {len(found_links)}, nowych: {len(new_links)}")

    if not found_links and not raw_content.strip():
        print("Nie udało się pobrać żadnych danych ze źródeł. Kończę bez wysyłania maila.")
        return

    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    prompt = f"""
Jesteś doradcą motoryzacyjnym. Przygotuj przejrzysty, codzienny raport w formacie HTML (bez znaczników ```html, sam czysty kod HTML do wklejenia w treść maila).

KRYTERIA UŻYTKOWNIKA:
- Budżet: max 15 000 PLN lub 3500 EUR
- Skrzynia: WYŁĄCZNIE automatyczna
- Paliwo: Benzyna (lub benzyna+LPG)
- Nadwozie: 4 lub 5 drzwi, OBOWIĄZKOWO klimatyzacja
- Dopuszczalne modele: Toyota (Yaris, Auris, Corolla), Seat 1,6MPI (Altea, Ibiza, Toledo), Audi A3 1,6MPI, Honda Jazz.

ZASADY FILTROWANIA I STRUKTURY RAPORTU:
1. Przeanalizuj zebrane ogłoszenia. Skup się szczególnie na nowych linkach: {new_links[:20]}.
2. Odrzuć auta uszkodzone, 3-drzwiowe, diesle oraz inne modele niż wymienione. Jeśli na karcie z listy nie podano wprost informacji o klimatyzacji lub liczbie drzwi, NIE odrzucaj oferty — uwzględnij ją i zaznacz, że wymaga potwierdzenia klimatyzacji/liczby drzwi w ogłoszeniu.
3. Podziel raport dokładnie na TRZY sekcje:
  - <b>🏆 TOP 5 najlepszych ofert ogółem</b> — wybierz maksymalnie 5 najbardziej opłacalnych i najlepiej dopasowanych ogłoszeń ze wszystkich źródeł łącznie. Jeśli w nowych linkach nie ma nic ciekawego, napisz krótko, że dzisiaj brak nowych perełek spełniających wszystkie kryteria, i podaj TOP 5 (lub tyle, ile spełnia kryteria) najciekawszych aktywnych ofert z listy.
  - <b>🌐 Po maksymalnie 3 najlepsze oferty z każdego serwisu</b> — utwórz podsekcje dla każdego serwisu (Otomoto, AutoScout24) i wypisz w każdej po maksymalnie 3 najlepsze oferty z danego serwisu. Jeśli dany serwis nie ma żadnej pasującej oferty lub nie udało się pobrać z niego danych, napisz krótko: „Brak pasujących ofert w tym serwisie”.
  - <b>:-) Maksymalnie 3 najlepsze oferty dla województw dolnośląskiego i lubuskiego (Otomoto)</b> — utwórz podsekcje dla województw dolnośląskiego i lubuskiego z serwisu Otomoto i wypisz w każdej po maksymalnie 3 najlepsze oferty. Jeśli w danym województwie nie ma żadnej pasującej oferty lub nie udało się pobrać danych, napisz krótko: „Brak pasujących ofert w tym serwisie”.
4. Dla każdego wymienionego ogłoszenia wypisz:
  - Model, rocznik, silnik, przebieg i cenę
  - Krótką ocenę techniczną (uwaga: ostrzeż jeśli w Toyocie to zautomatyzowana skrzynia MMT zamiast klasycznego automatu, w Hondzie Jazz sprawdź czy to CVT, a w Audi/Seacie zwróć uwagę na stan skrzyni Tiptronic/DSG)
  - Klikalny link <a href="...">Zobacz ogłoszenie</a>
5. KRYTYCZNE: W atrybucie href="..." wstawiaj WYŁĄCZNIE wartość z pola DOKŁADNY_LINK przypisanego bezpośrednio do danej oferty. Nigdy nie wstawiaj linków do stron głównych portali (np. otomoto.pl, autoscout24.pl) ani linków do wyszukiwań. Jeśli oferta nie ma dokładnego linku do ogłoszenia, pomiń ją.

DANE Z PORTALI:
{raw_content[:28000]}
""".strip()

    html_report = generate_report_with_retry(client, prompt)

    today = datetime.now().strftime("%d.%m.%Y")
    subject = f"🚗 Raport Aut (Automat / Benzyna / Klima) - {today}"
    send_email(subject, html_report)

    if new_links:
        seen_urls.update(new_links)
        save_seen_urls(seen_urls)

    print("Raport wysłany pomyślnie.")


if __name__ == "__main__":
    main()
