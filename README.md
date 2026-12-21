# ESP32 Wi-Fi controller (CSEN B403)

## Setup
1. Flash MicroPython 1.29.0 or newer; check with `import os; os.uname()`.
2. In `device/config.py` set the team number and password.
3. Upload every file in `device/` to the root of the board, e.g. `cd device && mpremote cp *.py index.html :`
4. Plug a jumper wire into GPIO 4 and do not touch it while the board boots.
5. Join `CN-TeamNN`. On phones use the real MAC (iPhone: Private Wi-Fi Address Off or Fixed; Android: Use device MAC).
6. Open `http://192.168.4.1/`. The 403 page shows your MAC; add it to `ALLOWED_MACS`, upload `config.py` and restart. Register the curl laptop too.

Tests on a computer: `python -m unittest discover tests`

## Design decisions
- **Wi-Fi:** the ESP32 is its own WPA2 access point, so no router or internet is needed. The password keeps outsiders off the network and encrypts the radio link.
- **IP and DHCP:** the ESP32 is 192.168.4.1 and its DHCP server assigns client addresses. The station list links each IP to a MAC.
- **TCP:** our own server on port 80. One loop uses `select` to watch all sockets, so no threads are needed. Idle clients are dropped after 5 s, requests are limited in size, and a disconnect only closes that socket. The touch pin is sampled every 100 ms in the same loop.
- **HTTP and JSON:** one request per connection (`Connection: close`). The body is read up to `Content-Length`. Access is checked first, then route and body (200, 400, 403, 404).
- **Dashboard:** polls every 500 ms, so all phones converge on the same state.

## MAC access control
The client's IP is looked up in the station list and its MAC compared with the allow-list. An unknown MAC is refused.

Limitations:
1. A MAC can be spoofed, and allowed addresses are visible to anyone listening.
2. Phones may randomise their MAC, locking out a registered owner.
3. It identifies a network interface, not a person.
4. HTTP has no encryption of its own; anyone with the Wi-Fi password may be able to read traffic.
5. The list is fixed in a file and needs a restart to change.

## Test from the laptop
    curl -i http://192.168.4.1/api/status
    curl -i -X POST -H "Content-Type: application/json" -d '{"state":"on"}' http://192.168.4.1/api/led
    curl -o /dev/null -s -w "%{time_total}\n" http://192.168.4.1/api/status

## Performance metrics
Measure on your own board, at least 10 times each, and record every reading here.
- Latency: phone at 1 m and at the far end of the room (the dashboard shows the round trip).
- Touch delay: film the wire and screen together. Expect up to about 100 ms sampling plus 500 ms polling, plus network time.

## AI use
The initial code and this README were generated with an AI assistant (Claude), then checked by the team.
