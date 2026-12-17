import argparse
import json
import logging
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen

LOGGER = logging.getLogger(__name__)
USER_AGENT = "BeyondTheGrid/1.0"

# Formula One car photo by Mac Edmunds on Wikimedia Commons, licensed CC BY-SA 4.0.
FORMULA1_CAR_IMAGE_URL = (
    "https://upload.wikimedia.org/wikipedia/commons/thumb/a/af/"
    "APEX_MOVIE_F1CAR.jpg/1280px-APEX_MOVIE_F1CAR.jpg"
)

DRIVER_PROFILES = [
    {"name": "George Russell", "team": "Mercedes", "profileUrl": "https://www.formula1.com/en/drivers/george-russell", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/mercedes/georus01/2026mercedesgeorus01right.webp", "photoAlt": "George Russell, Mercedes"},
    {"name": "Kimi Antonelli", "team": "Mercedes", "profileUrl": "https://www.formula1.com/en/drivers/kimi-antonelli", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/mercedes/andant01/2026mercedesandant01right.webp", "photoAlt": "Kimi Antonelli, Mercedes"},
    {"name": "Charles Leclerc", "team": "Ferrari", "profileUrl": "https://www.formula1.com/en/drivers/charles-leclerc", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/ferrari/chalec01/2026ferrarichalec01right.webp", "photoAlt": "Charles Leclerc, Ferrari"},
    {"name": "Lewis Hamilton", "team": "Ferrari", "profileUrl": "https://www.formula1.com/en/drivers/lewis-hamilton", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/ferrari/lewham01/2026ferrarilewham01right.webp", "photoAlt": "Lewis Hamilton, Ferrari"},
    {"name": "Max Verstappen", "team": "Red Bull Racing", "profileUrl": "https://www.formula1.com/en/drivers/max-verstappen", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/redbullracing/maxver01/2026redbullracingmaxver01right.webp", "photoAlt": "Max Verstappen, Red Bull Racing"},
    {"name": "Isack Hadjar", "team": "Red Bull Racing", "profileUrl": "https://www.formula1.com/en/drivers/isack-hadjar", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/redbullracing/isahad01/2026redbullracingisahad01right.webp", "photoAlt": "Isack Hadjar, Red Bull Racing"},
    {"name": "Lando Norris", "team": "McLaren", "profileUrl": "https://www.formula1.com/en/drivers/lando-norris", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/mclaren/lannor01/2026mclarenlannor01right.webp", "photoAlt": "Lando Norris, McLaren"},
    {"name": "Oscar Piastri", "team": "McLaren", "profileUrl": "https://www.formula1.com/en/drivers/oscar-piastri", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/mclaren/oscpia01/2026mclarenoscpia01right.webp", "photoAlt": "Oscar Piastri, McLaren"},
    {"name": "Liam Lawson", "team": "Racing Bulls", "profileUrl": "https://www.formula1.com/en/drivers/liam-lawson", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/racingbulls/lialaw01/2026racingbullslialaw01right.webp", "photoAlt": "Liam Lawson, Racing Bulls"},
    {"name": "Arvid Lindblad", "team": "Racing Bulls", "profileUrl": "https://www.formula1.com/en/drivers/arvid-lindblad", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/racingbulls/arvlin01/2026racingbullsarvlin01right.webp", "photoAlt": "Arvid Lindblad, Racing Bulls"},
    {"name": "Pierre Gasly", "team": "Alpine", "profileUrl": "https://www.formula1.com/en/drivers/pierre-gasly", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/alpine/piegas01/2026alpinepiegas01right.webp", "photoAlt": "Pierre Gasly, Alpine"},
    {"name": "Franco Colapinto", "team": "Alpine", "profileUrl": "https://www.formula1.com/en/drivers/franco-colapinto", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/alpine/fracol01/2026alpinefracol01right.webp", "photoAlt": "Franco Colapinto, Alpine"},
    {"name": "Oliver Bearman", "team": "Haas F1 Team", "profileUrl": "https://www.formula1.com/en/drivers/oliver-bearman", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/haasf1team/olibea01/2026haasf1teamolibea01right.webp", "photoAlt": "Oliver Bearman, Haas F1 Team"},
    {"name": "Rafael Camara", "team": "Haas F1 Team", "profileUrl": "https://www.formula1.com/en/drivers/rafael-camara", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/haasf1team/rafcam01/2026haasf1teamrafcam01right.webp", "photoAlt": "Rafael Camara, Haas F1 Team"},
    {"name": "Nico Hulkenberg", "team": "Audi", "profileUrl": "https://www.formula1.com/en/drivers/nico-hulkenberg", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/audi/nichul01/2026audinichul01right.webp", "photoAlt": "Nico Hulkenberg, Audi"},
    {"name": "Gabriel Bortoleto", "team": "Audi", "profileUrl": "https://www.formula1.com/en/drivers/gabriel-bortoleto", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/audi/gabbor01/2026audigabbor01right.webp", "photoAlt": "Gabriel Bortoleto, Audi"},
    {"name": "Carlos Sainz", "team": "Williams", "profileUrl": "https://www.formula1.com/en/drivers/carlos-sainz", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/williams/carsai01/2026williamscarsai01right.webp", "photoAlt": "Carlos Sainz, Williams"},
    {"name": "Alexander Albon", "team": "Williams", "profileUrl": "https://www.formula1.com/en/drivers/alexander-albon", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/williams/alealb01/2026williamsalealb01right.webp", "photoAlt": "Alexander Albon, Williams"},
    {"name": "Fernando Alonso", "team": "Aston Martin", "profileUrl": "https://www.formula1.com/en/drivers/fernando-alonso", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/astonmartin/feralo01/2026astonmartinferalo01right.webp", "photoAlt": "Fernando Alonso, Aston Martin"},
    {"name": "Lance Stroll", "team": "Aston Martin", "profileUrl": "https://www.formula1.com/en/drivers/lance-stroll", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/astonmartin/lanstr01/2026astonmartinlanstr01right.webp", "photoAlt": "Lance Stroll, Aston Martin"},
    {"name": "Sergio Perez", "team": "Cadillac", "profileUrl": "https://www.formula1.com/en/drivers/sergio-perez", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/cadillac/serper01/2026cadillacserper01right.webp", "photoAlt": "Sergio Perez, Cadillac"},
    {"name": "Valtteri Bottas", "team": "Cadillac", "profileUrl": "https://www.formula1.com/en/drivers/valtteri-bottas", "photo": "https://media.formula1.com/image/upload/c_lfill,w_440/q_auto/d_common:f1:2026:fallback:driver:2026fallbackdriverright.webp/v1740000001/common/f1/2026/cadillac/valbot01/2026cadillacvalbot01right.webp", "photoAlt": "Valtteri Bottas, Cadillac"},
]

DRIVER_STATS_2026 = {
    "George Russell": {"appearances": 23, "finishes": 20, "wins": 3},
    "Kimi Antonelli": {"appearances": 23, "finishes": 22, "wins": 10},
    "Charles Leclerc": {"appearances": 23, "finishes": 20, "wins": 1},
    "Lewis Hamilton": {"appearances": 23, "finishes": 22, "wins": 1},
    "Max Verstappen": {"appearances": 23, "finishes": 19, "wins": 5},
    "Isack Hadjar": {"appearances": 20, "finishes": 18, "wins": 0},
    "Lando Norris": {"appearances": 23, "finishes": 19, "wins": 3},
    "Oscar Piastri": {"appearances": 23, "finishes": 20, "wins": 0},
    "Liam Lawson": {"appearances": 23, "finishes": 22, "wins": 0},
    "Arvid Lindblad": {"appearances": 23, "finishes": 18, "wins": 0},
    "Pierre Gasly": {"appearances": 23, "finishes": 21, "wins": 0},
    "Franco Colapinto": {"appearances": 23, "finishes": 20, "wins": 0},
    "Oliver Bearman": {"appearances": 23, "finishes": 17, "wins": 0},
    "Rafael Camara": {"appearances": 4, "finishes": 4, "wins": 0},
    "Nico Hulkenberg": {"appearances": 23, "finishes": 19, "wins": 0},
    "Gabriel Bortoleto": {"appearances": 23, "finishes": 20, "wins": 0},
    "Carlos Sainz": {"appearances": 23, "finishes": 20, "wins": 0},
    "Alexander Albon": {"appearances": 23, "finishes": 14, "wins": 0},
    "Fernando Alonso": {"appearances": 23, "finishes": 14, "wins": 0},
    "Lance Stroll": {"appearances": 23, "finishes": 8, "wins": 0},
    "Sergio Perez": {"appearances": 23, "finishes": 17, "wins": 0},
    "Valtteri Bottas": {"appearances": 23, "finishes": 11, "wins": 0},
}

# Race weekends and race-session UTC start times from the official 2027 F1 calendar.
# The browser converts each start time to the circuit's local time zone.
CALENDAR_EVENTS = [
    {"round": 1, "name": "Bahrain Grand Prix", "weekend": "12-14 Mar", "raceStartUtc": "2027-03-14T15:00:00Z", "timeZone": "Asia/Bahrain", "location": "Bahrain International Circuit, Sakhir, Bahrain", "url": "https://www.formula1.com/en/racing/2027/bahrain"},
    {"round": 2, "name": "Saudi Arabian Grand Prix", "weekend": "19-21 Mar", "raceStartUtc": "2027-03-21T18:00:00Z", "timeZone": "Asia/Riyadh", "location": "Jeddah Corniche Circuit, Jeddah, Saudi Arabia", "url": "https://www.formula1.com/en/racing/2027/saudi-arabia"},
    {"round": 3, "name": "Australian Grand Prix", "weekend": "2-4 Apr", "raceStartUtc": "2027-04-04T05:00:00Z", "timeZone": "Australia/Melbourne", "location": "Albert Park Grand Prix Circuit, Melbourne, Australia", "url": "https://www.formula1.com/en/racing/2027/australia"},
    {"round": 4, "name": "Japanese Grand Prix", "weekend": "9-11 Apr", "raceStartUtc": "2027-04-11T06:00:00Z", "timeZone": "Asia/Tokyo", "location": "Suzuka International Racing Course, Suzuka, Japan", "url": "https://www.formula1.com/en/racing/2027/japan"},
    {"round": 5, "name": "Chinese Grand Prix", "weekend": "16-18 Apr", "raceStartUtc": "2027-04-18T07:00:00Z", "timeZone": "Asia/Shanghai", "location": "Shanghai International Circuit, Shanghai, China", "url": "https://www.formula1.com/en/racing/2027/china"},
    {"round": 6, "name": "Miami Grand Prix", "weekend": "30 Apr-2 May", "raceStartUtc": "2027-05-02T20:00:00Z", "timeZone": "America/New_York", "location": "Miami International Autodrome, Miami Gardens, Florida, USA", "url": "https://www.formula1.com/en/racing/2027/miami"},
    {"round": 7, "name": "Canadian Grand Prix", "weekend": "21-23 May", "raceStartUtc": "2027-05-23T19:00:00Z", "timeZone": "America/Toronto", "location": "Circuit Gilles-Villeneuve, Montreal, Quebec, Canada", "url": "https://www.formula1.com/en/racing/2027/canada"},
    {"round": 8, "name": "Monaco Grand Prix", "weekend": "4-6 Jun", "raceStartUtc": "2027-06-06T13:00:00Z", "timeZone": "Europe/Monaco", "location": "Circuit de Monaco, Monte Carlo, Monaco", "url": "https://www.formula1.com/en/racing/2027/monaco"},
    {"round": 9, "name": "Portuguese Grand Prix", "weekend": "18-20 Jun", "raceStartUtc": "2027-06-20T14:00:00Z", "timeZone": "Europe/Lisbon", "location": "Algarve International Circuit, Portimão, Portugal", "url": "https://www.formula1.com/en/racing/2027/portugal"},
    {"round": 10, "name": "British Grand Prix", "weekend": "2-4 Jul", "raceStartUtc": "2027-07-04T14:00:00Z", "timeZone": "Europe/London", "location": "Silverstone Circuit, Silverstone, United Kingdom", "url": "https://www.formula1.com/en/racing/2027/great-britain"},
    {"round": 11, "name": "Austrian Grand Prix", "weekend": "9-11 Jul", "raceStartUtc": "2027-07-11T13:00:00Z", "timeZone": "Europe/Vienna", "location": "Red Bull Ring, Spielberg, Austria", "url": "https://www.formula1.com/en/racing/2027/austria"},
    {"round": 12, "name": "Belgian Grand Prix", "weekend": "23-25 Jul", "raceStartUtc": "2027-07-25T13:00:00Z", "timeZone": "Europe/Brussels", "location": "Circuit de Spa-Francorchamps, Stavelot, Belgium", "url": "https://www.formula1.com/en/racing/2027/belgium"},
    {"round": 13, "name": "Hungarian Grand Prix", "weekend": "30 Jul-1 Aug", "raceStartUtc": "2027-08-01T13:00:00Z", "timeZone": "Europe/Budapest", "location": "Hungaroring, Mogyoród, Hungary", "url": "https://www.formula1.com/en/racing/2027/hungary"},
    {"round": 14, "name": "Italian Grand Prix", "weekend": "3-5 Sep", "raceStartUtc": "2027-09-05T13:00:00Z", "timeZone": "Europe/Rome", "location": "Autodromo Nazionale Monza, Monza, Italy", "url": "https://www.formula1.com/en/racing/2027/italy"},
    {"round": 15, "name": "Spanish Grand Prix", "weekend": "10-12 Sep", "raceStartUtc": "2027-09-12T13:00:00Z", "timeZone": "Europe/Madrid", "location": "Madring, Madrid, Spain", "url": "https://www.formula1.com/en/racing/2027/spain"},
    {"round": 16, "name": "Azerbaijan Grand Prix", "weekend": "24-26 Sep", "raceStartUtc": "2027-09-26T11:00:00Z", "timeZone": "Asia/Baku", "location": "Baku City Circuit, Baku, Azerbaijan", "url": "https://www.formula1.com/en/racing/2027/azerbaijan"},
    {"round": 17, "name": "Turkish Grand Prix", "weekend": "1-3 Oct", "raceStartUtc": "2027-10-03T12:00:00Z", "timeZone": "Europe/Istanbul", "location": "Istanbul Park, Istanbul, Türkiye", "url": "https://www.formula1.com/en/racing/2027/turkey"},
    {"round": 18, "name": "Singapore Grand Prix", "weekend": "8-10 Oct", "raceStartUtc": "2027-10-10T12:00:00Z", "timeZone": "Asia/Singapore", "location": "Marina Bay Street Circuit, Singapore", "url": "https://www.formula1.com/en/racing/2027/singapore"},
    {"round": 19, "name": "United States Grand Prix", "weekend": "22-24 Oct", "raceStartUtc": "2027-10-24T20:00:00Z", "timeZone": "America/Chicago", "location": "Circuit of The Americas, Austin, Texas, USA", "url": "https://www.formula1.com/en/racing/2027/united-states"},
    {"round": 20, "name": "Mexico City Grand Prix", "weekend": "29-31 Oct", "raceStartUtc": "2027-10-31T20:00:00Z", "timeZone": "America/Mexico_City", "location": "Autódromo Hermanos Rodríguez, Mexico City, Mexico", "url": "https://www.formula1.com/en/racing/2027/mexico"},
    {"round": 21, "name": "São Paulo Grand Prix", "weekend": "5-7 Nov", "raceStartUtc": "2027-11-07T17:00:00Z", "timeZone": "America/Sao_Paulo", "location": "Autódromo José Carlos Pace (Interlagos), São Paulo, Brazil", "url": "https://www.formula1.com/en/racing/2027/brazil"},
    {"round": 22, "name": "Las Vegas Grand Prix", "weekend": "18-20 Nov", "raceStartUtc": "2027-11-21T04:00:00Z", "timeZone": "America/Los_Angeles", "location": "Las Vegas Strip Circuit, Las Vegas, Nevada, USA", "url": "https://www.formula1.com/en/racing/2027/las-vegas"},
    {"round": 23, "name": "Qatar Grand Prix", "weekend": "3-5 Dec", "raceStartUtc": "2027-12-05T16:00:00Z", "timeZone": "Asia/Qatar", "location": "Lusail International Circuit, Lusail, Qatar", "url": "https://www.formula1.com/en/racing/2027/qatar"},
    {"round": 24, "name": "Abu Dhabi Grand Prix", "weekend": "10-12 Dec", "raceStartUtc": "2027-12-12T13:00:00Z", "timeZone": "Asia/Dubai", "location": "Yas Marina Circuit, Abu Dhabi, United Arab Emirates", "url": "https://www.formula1.com/en/racing/2027/united-arab-emirates"},
]

# The generated single-page app. Python replaces the data placeholders before saving it.
APP_HTML = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Beyond the Grid</title>
  <style>
    :root {
      color-scheme: dark;
      --bg: #101114;
      --panel: #1b1d22;
      --muted: #a4a6ad;
      --red: #f04438;
      --red-text: #ff6961;
      --red-button: #b52a22;
      --white: #f5f5f5;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      background-color: var(--bg);
      /* The first layer darkens the local circuit photo so the text stays readable. */
      background-image:
        linear-gradient(rgba(16, 17, 20, .70), rgba(16, 17, 20, .84)),
        url("formula1-car.jpg");
      background-position: center, center 40%;
      background-size: cover, cover;
      background-repeat: no-repeat, no-repeat;
      background-attachment: fixed, fixed;
      color: var(--white);
      font: 16px/1.5 system-ui, sans-serif;
    }
    header, main { width: min(1050px, 92%); margin: auto; }
    header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 22px 0;
      border-bottom: 1px solid #303137;
    }
    .brand { font-weight: 900; letter-spacing: .04em; }
    .brand span { color: var(--red-text); }
    .badge {
      color: var(--red-text);
      font-size: .75rem;
      font-weight: 800;
      letter-spacing: .12em;
      text-transform: uppercase;
    }
    .hero { padding: 56px 0 34px; }
    h1 { font-size: clamp(2.5rem, 8vw, 5rem); line-height: .98; margin: 12px 0; }
    h1 span { color: var(--red-text); }
    p { color: var(--muted); }
    .tabs { display: flex; flex-wrap: wrap; gap: 10px; margin: 20px 0; }
    button {
      border: 1px solid #3a3b42;
      border-radius: 6px;
      padding: 10px 15px;
      background: var(--panel);
      color: var(--white);
      cursor: pointer;
      font: inherit;
    }
    button[aria-pressed="true"], button:hover {
      border-color: var(--red-button);
      background: var(--red-button);
    }
    .card {
      background: var(--panel);
      border: 1px solid #303137;
      border-radius: 10px;
      padding: 24px;
    }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; }
    .stat { color: var(--muted); font-size: .9rem; }
    .stat strong { display: block; color: var(--white); font-size: 1.25rem; }
    .accent { border-left: 4px solid var(--red); }
    .calendar-intro { grid-column: 1 / -1; margin: 0 0 4px; }
    .content-card h2 { margin: 10px 0; }
    .content-card p { margin: 8px 0; }
    .content-card a, .calendar-intro a { color: var(--red-text); }
    .driver-photo {
      width: 100%;
      aspect-ratio: 4 / 5;
      object-fit: cover;
      object-position: center top;
      border-radius: 6px;
    }
    .driver-card {
      display: flex;
      flex-direction: column;
      align-items: stretch;
    }
    .driver-card-header {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
      margin-bottom: 12px;
    }
    .driver-card.champion {
      border-color: #d6ad45;
      background: linear-gradient(145deg, #332b17, var(--panel) 62%);
      box-shadow: 0 0 0 1px rgba(214, 173, 69, .35);
    }
    .champion-trophy {
      padding: 4px 10px;
      border: 1px solid #d6ad45;
      border-radius: 999px;
      background: #4a3b18;
      color: #ffe08a;
      font-weight: 800;
      white-space: nowrap;
    }
    .driver-card h2 { min-height: 3em; }
    .driver-stats {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 8px;
      margin: 12px 0;
    }
    .driver-stats div {
      padding: 8px 4px;
      border-radius: 6px;
      background: #25272d;
      text-align: center;
    }
    .driver-stats dt { color: var(--muted); font-size: .72rem; }
    .driver-stats dd { margin: 2px 0 0; font-size: 1.2rem; font-weight: 800; }
    .circuit-map {
      width: 100%;
      aspect-ratio: 16 / 10;
      object-fit: contain;
      border-radius: 6px;
      margin-bottom: 14px;
      background: #f5f5f5;
      padding: 10px;
    }
    .photo-credit { font-size: .8rem; }
    footer { width: min(1050px, 92%); margin: 45px auto 24px; color: var(--muted); font-size: .85rem; }
  </style>
</head>
<body>
  <!-- Branding shared by every dashboard section. -->
  <header>
    <div class="brand">BEYOND <span>THE GRID</span></div>
    <div class="badge">Race culture, explored</div>
  </header>

  <!-- Main heading and the section buttons stay visible while the content changes. -->
  <main>
    <section class="hero">
      <h1>Beyond<br><span>The Grid</span></h1>
      <p>Explore the strategy, circuits, and stories behind every race.</p>
    </section>

    <!-- Each button selects a section rendered into this region. -->
    <nav class="tabs" aria-label="Dashboard sections">
      <button data-section="calendar" aria-pressed="true">2027 calendar</button>
      <button data-section="drivers" aria-pressed="false">Drivers</button>
      <button data-section="news" aria-pressed="false">F1 news</button>
    </nav>

    <section id="content" aria-live="polite"></section>
  </main>

  <footer>
    Background photo: <a href="https://commons.wikimedia.org/wiki/File:APEX_MOVIE_F1CAR.jpg" target="_blank" rel="noopener noreferrer">Formula One car by Mac Edmunds</a>,
    via Wikimedia Commons, licensed under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a>. Cropped and darkened with an overlay.
    Driver portrait: <a href="https://commons.wikimedia.org/wiki/File:2024-08-25_Motorsport,_Formel_1,_Gro%C3%9Fer_Preis_der_Niederlande_2024_STP_3973_by_Stepro_(portrait_cropped).jpg" target="_blank" rel="noopener noreferrer">Max Verstappen by Steffen Prößdorf</a>,
    licensed under <a href="https://creativecommons.org/licenses/by-sa/4.0/" target="_blank" rel="noopener noreferrer">CC BY-SA 4.0</a>.
    News headlines are sourced from Formula1.com when this app is generated. This independent fan concept is not affiliated with or endorsed by Formula 1.
  </footer>

  <script>
    // Python embeds the latest headlines here when it generates or refreshes the app.
    const f1News = __F1_NEWS_JSON__;
    const calendarEvents = __CALENDAR_JSON__;
    const driverProfiles = __DRIVER_PROFILES_JSON__;
    const driverStats = __DRIVER_STATS_2026_JSON__;
    const circuitMaps = {
      1: "2027tracksakhirdetailed",
      2: "2027trackjeddahdetailed",
      3: "2027trackmelbournedetailed",
      4: "2027tracksuzukadetailed",
      5: "2027trackshanghaidetailed",
      6: "2027trackmiamidetailed",
      7: "2027trackmontrealdetailed",
      8: "2027trackmontecarlodetailed",
      9: "2027trackalgarveinternationalcircuitdetailed",
      10: "2027tracksilverstonedetailed",
      11: "2027trackspielbergdetailed",
      12: "2027trackspafrancorchampsdetailed",
      13: "2027trackhungaroringdetailed",
      14: "2027trackmonzadetailed",
      15: "2027trackmadringdetailed",
      16: "2027trackbakudetailed",
      17: "2027trackistanbuldetailed",
      18: "2027tracksingaporedetailed",
      19: "2027trackaustindetailed",
      20: "2027trackmexicocitydetailed",
      21: "2027trackinterlagosdetailed",
      22: "2027tracklasvegasdetailed",
      23: "2027tracklusaildetailed",
      24: "2027trackyasmarinadetailed"
    };

    const content = document.querySelector("#content");
    const buttons = document.querySelectorAll("[data-section]");

    // Shared DOM helpers keep every section's cards and links consistent.
    function createGrid(...items) {
      const grid = document.createElement("div");
      grid.className = "grid";
      grid.append(...items);
      return grid;
    }

    function createExternalLink(url, label) {
      const link = document.createElement("a");
      link.href = url;
      link.textContent = label;
      link.target = "_blank";
      link.rel = "noopener noreferrer";
      return link;
    }

    function createCard(badgeText, titleText, details, url, linkText) {
      const card = document.createElement("article");
      card.className = "card accent content-card";

      const badge = document.createElement("div");
      badge.className = "badge";
      badge.textContent = badgeText;

      const title = document.createElement("h2");
      title.textContent = titleText;
      card.append(badge, title);

      details.forEach(detail => {
        const paragraph = document.createElement("p");
        paragraph.textContent = detail;
        card.append(paragraph);
      });

      if (url) {
        const link = createExternalLink(url, linkText);
        link.setAttribute("aria-label", `${linkText}: ${titleText}`);
        card.append(link);
      }
      return card;
    }

    // Format F1's UTC race timestamp in the time zone of its circuit.
    function formatLocalRaceStart(event) {
      return new Intl.DateTimeFormat("en-GB", {
        weekday: "short",
        day: "numeric",
        month: "short",
        hour: "2-digit",
        minute: "2-digit",
        timeZone: event.timeZone,
        timeZoneName: "short"
      }).format(new Date(event.raceStartUtc));
    }

    // Build calendar cards from the official race data embedded by Python.
    function renderCalendar() {
      const wrapper = createGrid();

      const intro = document.createElement("p");
      intro.className = "calendar-intro";
      intro.append("Dates and race starts follow the published 2027 F1 schedule. Times are shown in circuit-local time; schedules can change. ");
      intro.append(createExternalLink(
        "https://www.formula1.com/en/racing/2027",
        "Official calendar"
      ));
      wrapper.append(intro);

      calendarEvents.forEach(event => {
        const card = createCard(
          `Round ${event.round}`,
          event.name,
          [
            `Weekend: ${event.weekend} 2027`,
            `Race start: ${formatLocalRaceStart(event)}`,
            `Location: ${event.location}`
          ],
          event.url,
          "Event details"
        );
        if (circuitMaps[event.round]) {
          const map = document.createElement("img");
          map.className = "circuit-map";
          map.src = `https://media.formula1.com/image/upload/c_fit,h_704/q_auto/v1740000001/common/f1/2027/track/${circuitMaps[event.round]}.webp`;
          map.alt = `Circuit map for ${event.location}`;
          map.loading = "lazy";
          card.prepend(map);
        }
        wrapper.append(card);
      });

      return wrapper;
    }

    function renderDrivers() {
      const wrapper = createGrid();
      const intro = document.createElement("p");
      intro.className = "calendar-intro";
      intro.append(
        "2026 Formula 1 driver line-up and race stats. Finishes count classified race results; DNFs are excluded. ",
        createExternalLink(
          "https://www.formula1.com/en/results/2026/drivers",
          "Official 2026 driver results"
        )
      );
      wrapper.append(intro);

      driverProfiles.forEach(driver => {
        const card = document.createElement("article");
        card.className = "card accent content-card driver-card";
        const cardHeader = document.createElement("div");
        cardHeader.className = "driver-card-header";

        const image = document.createElement("img");
        image.className = "driver-photo";
        image.src = driver.photo.replace("c_lfill,w_440", "c_fill,w_440,h_550,g_face");
        image.alt = driver.photoAlt;
        image.loading = "lazy";

        const badge = document.createElement("div");
        badge.className = "badge";
        badge.textContent = driver.team;
        cardHeader.append(badge);

        if (driver.name === "Kimi Antonelli") {
          card.classList.add("champion");
          const trophy = document.createElement("span");
          trophy.className = "champion-trophy";
          trophy.setAttribute("role", "img");
          trophy.setAttribute("aria-label", "2026 championship position 1");
          trophy.textContent = "🏆 1";
          cardHeader.append(trophy);
        }

        const title = document.createElement("h2");
        title.textContent = driver.name;

        const stats = driverStats[driver.name];
        const statsList = document.createElement("dl");
        statsList.className = "driver-stats";
        [
          ["Appearances", stats.appearances],
          ["Finishes", stats.finishes],
          ["Wins", stats.wins]
        ].forEach(([label, value]) => {
          const item = document.createElement("div");
          const term = document.createElement("dt");
          term.textContent = label;
          const description = document.createElement("dd");
          description.textContent = value;
          item.append(term, description);
          statsList.append(item);
        });

        const profileLink = createExternalLink(driver.profileUrl, "Official driver profile");
        card.append(cardHeader, image, title, statsList, profileLink);
        wrapper.append(card);
      });

      return wrapper;
    }

    // Create news cards with text nodes so headline text is not interpreted as HTML.
    function renderNews() {
      const cards = f1News.map(item => createCard(
        "Formula1.com",
        item.title,
        [],
        item.url,
        "Read article"
      ));
      return createGrid(...cards);
    }

    const sectionRenderers = {
      calendar: renderCalendar,
      drivers: renderDrivers,
      news: renderNews
    };

    // Replace the visible section and update which navigation button is selected.
    function showSection(name) {
      const renderSection = sectionRenderers[name];
      if (!renderSection) {
        throw new Error(`Unknown dashboard section: ${name}`);
      }

      content.replaceChildren(renderSection());
      buttons.forEach(button => {
        button.setAttribute("aria-pressed", String(button.dataset.section === name));
      });
    }

    buttons.forEach(button => {
      button.addEventListener("click", () => showSection(button.dataset.section));
    });

    // Open the 2027 calendar by default.
    showSection("calendar");
  </script>
</body>
</html>
"""


# Collect official F1 article links and the text nested inside each link.
class F1NewsParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.articles = []
        self.current_article = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        href = attributes.get("href", "")
        # Ignore other links on the page; only keep links to F1's latest articles.
        if tag == "a" and href.startswith("/en/latest/article/") and self.current_article is None:
            self.current_article = {"href": href, "title_parts": []}

    def handle_data(self, data):
        if self.current_article is not None:
            self.current_article["title_parts"].append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.current_article is not None:
            # Join text split across nested HTML elements into one readable headline.
            title = " ".join(" ".join(self.current_article["title_parts"]).split())
            href = self.current_article["href"]
            if title:
                self.articles.append({
                    "title": title,
                    "url": f"https://www.formula1.com{href}",
                })
            self.current_article = None


def fetch_url_bytes(url, timeout):
    request = Request(url, headers={"User-Agent": USER_AGENT})
    LOGGER.debug("Requesting %s", url)
    try:
        with urlopen(request, timeout=timeout) as response:
            data = response.read()
    except OSError:
        LOGGER.exception("Failed to fetch %s", url)
        raise

    LOGGER.debug("Received %d bytes from %s", len(data), url)
    return data


def fetch_f1_news():
    # Fetch the official news page; the request follows its redirect to Formula1.com.
    LOGGER.info("Fetching recent F1 headlines from Formula1.com")
    page = fetch_url_bytes("https://www.f1.com/en/latest", timeout=20)
    parser = F1NewsParser()
    parser.feed(page.decode("utf-8", errors="replace"))

    # Keep unique article links and show only the six newest entries found.
    articles = []
    seen_urls = set()
    for article in parser.articles:
        if article["url"] not in seen_urls:
            articles.append(article)
            seen_urls.add(article["url"])
        if len(articles) == 6:
            break

    if not articles:
        LOGGER.error("No F1 news articles were found on the official website.")
        raise RuntimeError("No F1 news articles were found on the official website.")
    LOGGER.info("Collected %d unique F1 headlines", len(articles))
    return articles


def serialize_for_javascript(data):
    return (
        json.dumps(data, ensure_ascii=True)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def build_app_html(news):
    return (
        APP_HTML.replace("__F1_NEWS_JSON__", serialize_for_javascript(news))
        .replace("__CALENDAR_JSON__", serialize_for_javascript(CALENDAR_EVENTS))
        .replace("__DRIVER_PROFILES_JSON__", serialize_for_javascript(DRIVER_PROFILES))
        .replace("__DRIVER_STATS_2026_JSON__", serialize_for_javascript(DRIVER_STATS_2026))
    )


def ensure_jpeg_asset(output_dir, filename, image_url, description):
    image_path = output_dir / filename
    if image_path.exists():
        if not image_path.is_file():
            raise FileExistsError(f"Image path is not a file: {image_path}")
        LOGGER.info("Using existing %s image: %s", description, image_path)
        return

    LOGGER.info("Downloading the %s image", description)
    image_data = fetch_url_bytes(image_url, timeout=30)
    if not image_data.startswith(b"\xff\xd8"):
        message = f"The {description} image download was not a valid JPEG."
        LOGGER.error(message)
        raise RuntimeError(message)
    try:
        image_path.write_bytes(image_data)
    except OSError:
        LOGGER.exception("Failed to save the %s image to %s", description, image_path)
        raise
    LOGGER.info("Saved %s image: %s", description, image_path)


def main():
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    # --refresh is required to replace an app that has already been generated.
    parser = argparse.ArgumentParser(description="Create or refresh Beyond the Grid.")
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="refresh the generated app and its F1 news headlines",
    )
    args = parser.parse_args()

    action = "Refreshing" if args.refresh else "Generating"
    LOGGER.info("%s Beyond The Grid", action)

    output_dir = Path.cwd() / "beyond_the_grid"
    if output_dir.exists() and not output_dir.is_dir():
        message = f"Output path is not a folder: {output_dir}"
        LOGGER.error(message)
        raise FileExistsError(message)

    app_file = output_dir / "index.html"
    if app_file.exists():
        if not app_file.is_file():
            message = f"App path is not a file: {app_file}"
            LOGGER.error(message)
            raise FileExistsError(message)
        if not args.refresh:
            message = f"App already exists: {app_file}. Use --refresh to update it."
            LOGGER.error(message)
            raise FileExistsError(message)

    # Gather the news and background image before writing the updated page.
    news = fetch_f1_news()
    output_dir.mkdir(exist_ok=True)
    ensure_jpeg_asset(
        output_dir,
        "formula1-car.jpg",
        FORMULA1_CAR_IMAGE_URL,
        "Formula One car background",
    )
    try:
        app_file.write_text(build_app_html(news), encoding="utf-8")
    except OSError:
        LOGGER.exception("Failed to write the generated app to %s", app_file)
        raise
    LOGGER.info("App created: %s", app_file)


if __name__ == "__main__":
    main()