# ESP32 Wi-Fi controller (CSEN B403)

**Team 29** · CSEN B403 Introduction to Communication Networks, Winter 2026 · Wi-Fi name: `CN-Team29`

| Member | GIU Berlin ID | Major | Part of the project |
| --- | --- | --- | --- |
| Arsany Sarhan | 22002167 | MET | Hardware and ESP32 configuration (`device/hardware.py`, `device/config.py`, `device/main.py`): LED initialisation and ON/OFF, touch sensor initialisation and touch counting, Wi-Fi access point start-up, connecting the hardware components to the rest of the application |
| Carol Sherif | 22002160 | MET | Networking and access control (`device/server.py`, `device/clients.py`): TCP server, handling multiple clients, receiving and parsing HTTP requests, socket connections and timeouts, identifying devices by MAC address, checking devices against the allow-list, handling network disconnections |
| Markella Fady | 22002172 | MET | Application, API and dashboard (`device/app.py`, `device/index.html`, `tests/test_project.py`, `README.md`): HTTP routing and API endpoints, returning the correct HTTP responses (200, 400, 403, 404), the mobile dashboard, the automated tests, the README |

## Setup
1. Flash MicroPython 1.29.0 or newer; check with `import os; os.uname()`.
2. In `device/config.py` set the team number and password.
3. Upload every file in `device/` to the root of the board, e.g. `cd device && mpremote cp *.py index.html :`
4. Plug a jumper wire into GPIO 4 and do not touch it while the board boots.
5. Join `CN-Team29`. On phones use the real MAC (iPhone: Private Wi-Fi Address Off or Fixed; Android: Use device MAC).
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
### Latency of GET /api/status

Round-trip time measured from a laptop on the ESP32's network with `curl -o /dev/null -s -w "%{time_total}\n" http://192.168.4.1/api/status`, 10 measurements per position.

| Reading | 1 m (ms) | Far end of room (ms) |
| --- | --- | --- |
| 1 | 38.7 | 67.3 |
| 2 | 52.5 | 53.7 |
| 3 | 52.0 | 93.8 |
| 4 | 51.9 | 69.9 |
| 5 | 45.6 | 55.6 |
| 6 | 52.5 | 64.4 |
| 7 | 48.0 | 92.7 |
| 8 | 46.9 | 113.1 |
| 9 | 45.0 | 102.7 |
| 10 | 40.6 | 97.0 |
| **Average** | **47.4** | **81.0** |
| Min to max | 38.7 to 52.5 | 53.7 to 113.1 |

**Comparison.** The far-end average is about 33.6 ms (71%) higher than at 1 m, and the values vary more (a 59 ms spread against 14 ms at 1 m). A weaker signal causes more frame retransmissions. Both results are far below the 500 ms polling interval, so users do not notice the difference.

### Touch delay

Delay from touching the pin until the counter increases on a phone, read from a video of the wire and the phone screen together, 10 touches. The video frame rate is 60 fps, and delay = frames / fps x 1000.

| Touch | Delay (ms) |
| --- | --- |
| 1 | 500 |
| 2 | 400 |
| 3 | 450 |
| 4 | 500 |
| 5 | 450 |
| 6 | 500 |
| 7 | 450 |
| 8 | 450 |
| 9 | 500 |
| 10 | 450 |
| **Average** | **465** |

**Comparison.** Over 10 touches the average delay was 465 ms (shortest 400 ms, longest 500 ms). The dashboard polls every 500 ms and the pin is read every 100 ms, so the delay is at most about 600 ms plus the round trip of about 50 ms. The average is close to the polling interval because a touch lands at a random moment between two polls and the counter only appears at the next poll.


