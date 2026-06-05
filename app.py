from flask import Flask, render_template, jsonify, request, Response, stream_with_context
from requests_oauthlib import OAuth1Session
import os
import json
import queue
import threading
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

# Credentials from Audiomack's public web JS bundle
AUDIOMACK_KEY    = os.environ.get("AUDIOMACK_KEY",    "audiomack-web")
AUDIOMACK_SECRET = os.environ.get("AUDIOMACK_SECRET", "bd8a07e9f23fbe9d808646b730f89b8e")
BASE_URL = "https://api.audiomack.com/v1"

def make_oauth():
    return OAuth1Session(AUDIOMACK_KEY, client_secret=AUDIOMACK_SECRET)


def search_country(code, name, query_terms):
    """Fetch the weekly top-songs chart for a country and return matching tracks."""
    oauth = make_oauth()
    matches = []
    page = 1

    while True:
        try:
            url = f"{BASE_URL}/chart/songs/weekly/page/{page}?country={code}&limit=20"
            resp = oauth.get(url)
            if resp.status_code != 200:
                break
            data = resp.json()
        except Exception as e:
            print(f"[{code}] error: {e}")
            break

        results = data.get("results", [])
        if not results:
            break

        for i, track in enumerate(results):
            title = (track.get("title") or "").lower()
            artist_raw = track.get("artist") or ""
            if isinstance(artist_raw, dict):
                artist_display = artist_raw.get("name", "")
                artist = artist_display.lower()
            else:
                artist_display = str(artist_raw)
                artist = artist_display.lower()

            combined = title + " " + artist
            if all(term in combined for term in query_terms):
                position = track.get("rank_data", {}).get("rank") or (page - 1) * 20 + i + 1
                url_slug = track.get("url_slug", "")
                matches.append({
                    "territory": name,
                    "territory_code": code,
                    "position": position,
                    "title": track.get("title", ""),
                    "artist": artist_display,
                    "song_url": f"https://audiomack.com/{url_slug}",
                    "chart_url": f"https://audiomack.com/top/songs",
                })

        # Only paginate if we got a full page
        if len(results) < 20 or page >= 5:
            break
        page += 1

    return matches


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/search")
def search():
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "Query required"}), 400

    query_terms = [t.lower() for t in q.split() if t]
    countries = COUNTRIES
    total = len(countries)
    result_queue = queue.Queue()

    def worker(country):
        matches = search_country(country["code"], country["name"], query_terms)
        result_queue.put((country, matches))

    executor = ThreadPoolExecutor(max_workers=20)
    for c in countries:
        executor.submit(worker, c)
    executor.shutdown(wait=False)

    def generate():
        completed = 0
        all_results = []

        while completed < total:
            try:
                country, matches = result_queue.get(timeout=60)
                completed += 1

                if matches:
                    all_results.extend(matches)
                    payload = json.dumps({
                        "type": "match",
                        "matches": matches,
                        "progress": {"completed": completed, "total": total},
                    })
                else:
                    payload = json.dumps({
                        "type": "progress",
                        "progress": {"completed": completed, "total": total},
                    })
                yield f"data: {payload}\n\n"

            except queue.Empty:
                break

        all_results.sort(key=lambda x: x["position"])
        yield f"data: {json.dumps({'type':'done','total_matches':len(all_results),'total_territories':total,'sorted_results':all_results})}\n\n"

    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


COUNTRIES = [
    {"code": "AF", "name": "🇦🇫 Afghanistan"},
    {"code": "AL", "name": "🇦🇱 Albania"},
    {"code": "DZ", "name": "🇩🇿 Algeria"},
    {"code": "AD", "name": "🇦🇩 Andorra"},
    {"code": "AO", "name": "🇦🇴 Angola"},
    {"code": "AG", "name": "🇦🇬 Antigua and Barbuda"},
    {"code": "AR", "name": "🇦🇷 Argentina"},
    {"code": "AM", "name": "🇦🇲 Armenia"},
    {"code": "AU", "name": "🇦🇺 Australia"},
    {"code": "AT", "name": "🇦🇹 Austria"},
    {"code": "AZ", "name": "🇦🇿 Azerbaijan"},
    {"code": "BS", "name": "🇧🇸 Bahamas"},
    {"code": "BH", "name": "🇧🇭 Bahrain"},
    {"code": "BD", "name": "🇧🇩 Bangladesh"},
    {"code": "BB", "name": "🇧🇧 Barbados"},
    {"code": "BY", "name": "🇧🇾 Belarus"},
    {"code": "BE", "name": "🇧🇪 Belgium"},
    {"code": "BZ", "name": "🇧🇿 Belize"},
    {"code": "BJ", "name": "🇧🇯 Benin"},
    {"code": "BT", "name": "🇧🇹 Bhutan"},
    {"code": "BO", "name": "🇧🇴 Bolivia"},
    {"code": "BA", "name": "🇧🇦 Bosnia and Herzegovina"},
    {"code": "BW", "name": "🇧🇼 Botswana"},
    {"code": "BR", "name": "🇧🇷 Brazil"},
    {"code": "BN", "name": "🇧🇳 Brunei"},
    {"code": "BG", "name": "🇧🇬 Bulgaria"},
    {"code": "BF", "name": "🇧🇫 Burkina Faso"},
    {"code": "BI", "name": "🇧🇮 Burundi"},
    {"code": "KH", "name": "🇰🇭 Cambodia"},
    {"code": "CM", "name": "🇨🇲 Cameroon"},
    {"code": "CA", "name": "🇨🇦 Canada"},
    {"code": "CV", "name": "🇨🇻 Cape Verde"},
    {"code": "CF", "name": "🇨🇫 Central African Republic"},
    {"code": "TD", "name": "🇹🇩 Chad"},
    {"code": "CL", "name": "🇨🇱 Chile"},
    {"code": "CN", "name": "🇨🇳 China"},
    {"code": "CO", "name": "🇨🇴 Colombia"},
    {"code": "KM", "name": "🇰🇲 Comoros"},
    {"code": "CG", "name": "🇨🇬 Congo"},
    {"code": "CR", "name": "🇨🇷 Costa Rica"},
    {"code": "HR", "name": "🇭🇷 Croatia"},
    {"code": "CU", "name": "🇨🇺 Cuba"},
    {"code": "CY", "name": "🇨🇾 Cyprus"},
    {"code": "CZ", "name": "🇨🇿 Czech Republic"},
    {"code": "DK", "name": "🇩🇰 Denmark"},
    {"code": "DJ", "name": "🇩🇯 Djibouti"},
    {"code": "DM", "name": "🇩🇲 Dominica"},
    {"code": "DO", "name": "🇩🇴 Dominican Republic"},
    {"code": "EC", "name": "🇪🇨 Ecuador"},
    {"code": "EG", "name": "🇪🇬 Egypt"},
    {"code": "SV", "name": "🇸🇻 El Salvador"},
    {"code": "GQ", "name": "🇬🇶 Equatorial Guinea"},
    {"code": "ER", "name": "🇪🇷 Eritrea"},
    {"code": "EE", "name": "🇪🇪 Estonia"},
    {"code": "SZ", "name": "🇸🇿 Eswatini"},
    {"code": "ET", "name": "🇪🇹 Ethiopia"},
    {"code": "FJ", "name": "🇫🇯 Fiji"},
    {"code": "FI", "name": "🇫🇮 Finland"},
    {"code": "FR", "name": "🇫🇷 France"},
    {"code": "GA", "name": "🇬🇦 Gabon"},
    {"code": "GM", "name": "🇬🇲 Gambia"},
    {"code": "GE", "name": "🇬🇪 Georgia"},
    {"code": "DE", "name": "🇩🇪 Germany"},
    {"code": "GH", "name": "🇬🇭 Ghana"},
    {"code": "GR", "name": "🇬🇷 Greece"},
    {"code": "GD", "name": "🇬🇩 Grenada"},
    {"code": "GT", "name": "🇬🇹 Guatemala"},
    {"code": "GN", "name": "🇬🇳 Guinea"},
    {"code": "GW", "name": "🇬🇼 Guinea-Bissau"},
    {"code": "GY", "name": "🇬🇾 Guyana"},
    {"code": "HT", "name": "🇭🇹 Haiti"},
    {"code": "HN", "name": "🇭🇳 Honduras"},
    {"code": "HU", "name": "🇭🇺 Hungary"},
    {"code": "IS", "name": "🇮🇸 Iceland"},
    {"code": "IN", "name": "🇮🇳 India"},
    {"code": "ID", "name": "🇮🇩 Indonesia"},
    {"code": "IR", "name": "🇮🇷 Iran"},
    {"code": "IQ", "name": "🇮🇶 Iraq"},
    {"code": "IE", "name": "🇮🇪 Ireland"},
    {"code": "IL", "name": "🇮🇱 Israel"},
    {"code": "IT", "name": "🇮🇹 Italy"},
    {"code": "JM", "name": "🇯🇲 Jamaica"},
    {"code": "JP", "name": "🇯🇵 Japan"},
    {"code": "JO", "name": "🇯🇴 Jordan"},
    {"code": "KZ", "name": "🇰🇿 Kazakhstan"},
    {"code": "KE", "name": "🇰🇪 Kenya"},
    {"code": "KI", "name": "🇰🇮 Kiribati"},
    {"code": "XK", "name": "🇽🇰 Kosovo"},
    {"code": "KW", "name": "🇰🇼 Kuwait"},
    {"code": "KG", "name": "🇰🇬 Kyrgyzstan"},
    {"code": "LA", "name": "🇱🇦 Laos"},
    {"code": "LV", "name": "🇱🇻 Latvia"},
    {"code": "LB", "name": "🇱🇧 Lebanon"},
    {"code": "LS", "name": "🇱🇸 Lesotho"},
    {"code": "LR", "name": "🇱🇷 Liberia"},
    {"code": "LY", "name": "🇱🇾 Libya"},
    {"code": "LI", "name": "🇱🇮 Liechtenstein"},
    {"code": "LT", "name": "🇱🇹 Lithuania"},
    {"code": "LU", "name": "🇱🇺 Luxembourg"},
    {"code": "MG", "name": "🇲🇬 Madagascar"},
    {"code": "MW", "name": "🇲🇼 Malawi"},
    {"code": "MY", "name": "🇲🇾 Malaysia"},
    {"code": "MV", "name": "🇲🇻 Maldives"},
    {"code": "ML", "name": "🇲🇱 Mali"},
    {"code": "MT", "name": "🇲🇹 Malta"},
    {"code": "MH", "name": "🇲🇭 Marshall Islands"},
    {"code": "MR", "name": "🇲🇷 Mauritania"},
    {"code": "MU", "name": "🇲🇺 Mauritius"},
    {"code": "MX", "name": "🇲🇽 Mexico"},
    {"code": "FM", "name": "🇫🇲 Micronesia"},
    {"code": "MD", "name": "🇲🇩 Moldova"},
    {"code": "MC", "name": "🇲🇨 Monaco"},
    {"code": "MN", "name": "🇲🇳 Mongolia"},
    {"code": "ME", "name": "🇲🇪 Montenegro"},
    {"code": "MA", "name": "🇲🇦 Morocco"},
    {"code": "MZ", "name": "🇲🇿 Mozambique"},
    {"code": "MM", "name": "🇲🇲 Myanmar"},
    {"code": "NA", "name": "🇳🇦 Namibia"},
    {"code": "NR", "name": "🇳🇷 Nauru"},
    {"code": "NP", "name": "🇳🇵 Nepal"},
    {"code": "NL", "name": "🇳🇱 Netherlands"},
    {"code": "NZ", "name": "🇳🇿 New Zealand"},
    {"code": "NI", "name": "🇳🇮 Nicaragua"},
    {"code": "NE", "name": "🇳🇪 Niger"},
    {"code": "NG", "name": "🇳🇬 Nigeria"},
    {"code": "KP", "name": "🇰🇵 North Korea"},
    {"code": "MK", "name": "🇲🇰 North Macedonia"},
    {"code": "NO", "name": "🇳🇴 Norway"},
    {"code": "OM", "name": "🇴🇲 Oman"},
    {"code": "PK", "name": "🇵🇰 Pakistan"},
    {"code": "PW", "name": "🇵🇼 Palau"},
    {"code": "PS", "name": "🇵🇸 Palestine"},
    {"code": "PA", "name": "🇵🇦 Panama"},
    {"code": "PG", "name": "🇵🇬 Papua New Guinea"},
    {"code": "PY", "name": "🇵🇾 Paraguay"},
    {"code": "PE", "name": "🇵🇪 Peru"},
    {"code": "PH", "name": "🇵🇭 Philippines"},
    {"code": "PL", "name": "🇵🇱 Poland"},
    {"code": "PT", "name": "🇵🇹 Portugal"},
    {"code": "QA", "name": "🇶🇦 Qatar"},
    {"code": "RO", "name": "🇷🇴 Romania"},
    {"code": "RU", "name": "🇷🇺 Russia"},
    {"code": "RW", "name": "🇷🇼 Rwanda"},
    {"code": "KN", "name": "🇰🇳 Saint Kitts and Nevis"},
    {"code": "LC", "name": "🇱🇨 Saint Lucia"},
    {"code": "VC", "name": "🇻🇨 Saint Vincent and the Grenadines"},
    {"code": "WS", "name": "🇼🇸 Samoa"},
    {"code": "SM", "name": "🇸🇲 San Marino"},
    {"code": "ST", "name": "🇸🇹 Sao Tome and Principe"},
    {"code": "SA", "name": "🇸🇦 Saudi Arabia"},
    {"code": "SN", "name": "🇸🇳 Senegal"},
    {"code": "RS", "name": "🇷🇸 Serbia"},
    {"code": "SC", "name": "🇸🇨 Seychelles"},
    {"code": "SL", "name": "🇸🇱 Sierra Leone"},
    {"code": "SG", "name": "🇸🇬 Singapore"},
    {"code": "SK", "name": "🇸🇰 Slovakia"},
    {"code": "SI", "name": "🇸🇮 Slovenia"},
    {"code": "SB", "name": "🇸🇧 Solomon Islands"},
    {"code": "SO", "name": "🇸🇴 Somalia"},
    {"code": "ZA", "name": "🇿🇦 South Africa"},
    {"code": "KR", "name": "🇰🇷 South Korea"},
    {"code": "SS", "name": "🇸🇸 South Sudan"},
    {"code": "ES", "name": "🇪🇸 Spain"},
    {"code": "LK", "name": "🇱🇰 Sri Lanka"},
    {"code": "SD", "name": "🇸🇩 Sudan"},
    {"code": "SR", "name": "🇸🇷 Suriname"},
    {"code": "SE", "name": "🇸🇪 Sweden"},
    {"code": "CH", "name": "🇨🇭 Switzerland"},
    {"code": "SY", "name": "🇸🇾 Syria"},
    {"code": "TW", "name": "🇹🇼 Taiwan"},
    {"code": "TJ", "name": "🇹🇯 Tajikistan"},
    {"code": "TZ", "name": "🇹🇿 Tanzania"},
    {"code": "TH", "name": "🇹🇭 Thailand"},
    {"code": "TL", "name": "🇹🇱 Timor-Leste"},
    {"code": "TG", "name": "🇹🇬 Togo"},
    {"code": "TO", "name": "🇹🇴 Tonga"},
    {"code": "TT", "name": "🇹🇹 Trinidad and Tobago"},
    {"code": "TN", "name": "🇹🇳 Tunisia"},
    {"code": "TR", "name": "🇹🇷 Turkey"},
    {"code": "TM", "name": "🇹🇲 Turkmenistan"},
    {"code": "TV", "name": "🇹🇻 Tuvalu"},
    {"code": "UG", "name": "🇺🇬 Uganda"},
    {"code": "UA", "name": "🇺🇦 Ukraine"},
    {"code": "AE", "name": "🇦🇪 United Arab Emirates"},
    {"code": "GB", "name": "🇬🇧 United Kingdom"},
    {"code": "US", "name": "🇺🇸 United States"},
    {"code": "UY", "name": "🇺🇾 Uruguay"},
    {"code": "UZ", "name": "🇺🇿 Uzbekistan"},
    {"code": "VU", "name": "🇻🇺 Vanuatu"},
    {"code": "VE", "name": "🇻🇪 Venezuela"},
    {"code": "VN", "name": "🇻🇳 Vietnam"},
    {"code": "YE", "name": "🇾🇪 Yemen"},
    {"code": "ZM", "name": "🇿🇲 Zambia"},
    {"code": "ZW", "name": "🇿🇼 Zimbabwe"},
    {"code": "CI", "name": "🇨🇮 Ivory Coast"},
]



if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
