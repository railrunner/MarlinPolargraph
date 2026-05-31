#!/usr/bin/env python3
from __future__ import annotations

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]

def read(path: str) -> str:
    p = ROOT / path
    if not p.exists():
        raise SystemExit(f"Missing file: {p}")
    return p.read_text(encoding="utf-8")

def write(path: str, content: str) -> None:
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print(f"updated: {path}")

def replace_once(text: str, old: str, new: str, *, label: str) -> str:
    if old in text:
        return text.replace(old, new, 1)
    if new in text:
        return text
    raise SystemExit(f"Anchor not found for {label}")

def ensure_block(text: str, marker: str, block: str, *, label: str) -> str:
    if block.strip() in text:
        return text
    if marker not in text:
        raise SystemExit(f"Marker not found for {label}")
    return text.replace(marker, block + "\n" + marker, 1)

# platformio.ini
path = "platformio.ini"
text = read(path)
text = replace_once(text, "default_envs = STM32F103RE_btt", "default_envs = esp32", label="default PlatformIO environment")
write(path, text)

# Marlin/Configuration_utils.h
path = "Marlin/Configuration_utils.h"
text = read(path)
text = replace_once(text, "#define MOTHERBOARD BOARD_BTT_SKR_E3_DIP //Tab", "#define MOTHERBOARD BOARD_MRR_ESPA", label="ESP32 motherboard")
text = replace_once(text, "#define SERIAL_PORT -1", "#define SERIAL_PORT 0", label="USB UART serial port")
text = replace_once(
    text,
    "#define SERIAL_PORT_2 1\n#define BAUDRATE_2 250000   // :[2400, 9600, 19200, 38400, 57600, 115200, 250000, 500000, 1000000] Enable to override BAUDRATE",
    "//#define SERIAL_PORT_2 1\n//#define BAUDRATE_2 250000",
    label="disable secondary UART",
)
text = replace_once(
    text,
    "#define X_DRIVER_TYPE  TMC2208_STANDALONE //Tab\n#define Y_DRIVER_TYPE  TMC2208_STANDALONE //Tab\n#define Z_DRIVER_TYPE  TMC2208 //Tab",
    "#define X_DRIVER_TYPE  A4988\n#define Y_DRIVER_TYPE  A4988",
    label="simple STEP/DIR drivers",
)
text = replace_once(text, "#define USE_ZMIN_PLUG //Tab\n#define USE_ZMAX_PLUG //Tab", "// No physical endstops are installed. Do not use G28.", label="remove Z endstops")
text = replace_once(
    text,
    "#define X_MAX_ENDSTOP_INVERTING true // Set to true to invert the logic of the endstop. //Tab\n#define Y_MAX_ENDSTOP_INVERTING true // Set to true to invert the logic of the endstop. //Tab\n#define Z_MAX_ENDSTOP_INVERTING true // Set to true to invert the logic of the endstop. //Tab",
    "//#define X_MAX_ENDSTOP_INVERTING true\n//#define Y_MAX_ENDSTOP_INVERTING true\n//#define Z_MAX_ENDSTOP_INVERTING true",
    label="remove endstop inversion settings",
)
extra_config = r'''// Real motor-axis offsets relative to the nominal upper-left / upper-right
// draw-area corners. Positive X points right; positive Y points up.
// Tune these values after measuring the physical machine.
#define POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM      0.0f
#define POLARGRAPH_LEFT_MOTOR_Y_OFFSET_MM      0.0f
#define POLARGRAPH_RIGHT_MOTOR_X_OFFSET_MM     0.0f
#define POLARGRAPH_RIGHT_MOTOR_Y_OFFSET_MM     0.0f

// Pen-lift servo. SERVO0_PIN is supplied by pins_MRR_ESPA.h.
#ifndef NUM_SERVOS
  #define NUM_SERVOS 1
#endif

// ESP32-hosted WiFi G-code socket.
// Connect to the AP and open a raw TCP connection to port 23.
#define POLARGRAPH_WIFI_SERIAL
#define POLARGRAPH_WIFI_AP_SSID       "Polargraph"
#define POLARGRAPH_WIFI_AP_PASSWORD   "polargraph"
#define POLARGRAPH_WIFI_TCP_PORT      23
'''
text = ensure_block(
    text,
    "//===========================================================================\n//============================== Endstop Settings ===========================",
    extra_config.rstrip(),
    label="headless ESP32 options",
)
write(path, text)

# Marlin/Configuration.h
path = "Marlin/Configuration.h"
text = read(path)
for old, new, label in [
    ("#define TEMP_SENSOR_0 1", "#define TEMP_SENSOR_0 0", "disable hotend sensor"),
    ("#define PIDTEMP          // See the PID Tuning Guide at https://reprap.org/wiki/PID_Tuning", "//#define PIDTEMP", "disable PIDTEMP"),
    ("#define USE_XMAX_PLUG", "//#define USE_XMAX_PLUG", "disable X max endstop"),
    ("#define USE_YMAX_PLUG", "//#define USE_YMAX_PLUG", "disable Y max endstop"),
    ("#define Z_MIN_PROBE_USES_Z_MIN_ENDSTOP_PIN", "//#define Z_MIN_PROBE_USES_Z_MIN_ENDSTOP_PIN", "disable Z probe"),
    ("#define SDSUPPORT", "//#define SDSUPPORT", "disable SD support"),
]:
    text = replace_once(text, old, new, label=label)
write(path, text)

# MRR ESPA pins
path = "Marlin/src/pins/esp32/pins_MRR_ESPA.h"
text = read(path)
servo_block = r'''//
// Pen-lift servo
//
#ifndef SERVO0_PIN
  #define SERVO0_PIN                          21
#endif
'''
text = ensure_block(text, "//\n// Steppers\n//", servo_block.rstrip(), label="servo pin")
write(path, text)

# Polargraph kinematics
path = "Marlin/src/module/polargraph.cpp"
text = read(path)
old = r'''void inverse_kinematics(const xyz_pos_t &raw) {
  const float x1 = raw.x - (draw_area_min.x), x2 = (draw_area_max.x) - raw.x, y = raw.y - (draw_area_max.y);
  delta.set(HYPOT(x1, y), HYPOT(x2, y), raw.z);
}'''
new = r'''#ifndef POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM
  #define POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM 0.0f
  #define POLARGRAPH_LEFT_MOTOR_Y_OFFSET_MM 0.0f
  #define POLARGRAPH_RIGHT_MOTOR_X_OFFSET_MM 0.0f
  #define POLARGRAPH_RIGHT_MOTOR_Y_OFFSET_MM 0.0f
#endif

void inverse_kinematics(const xyz_pos_t &raw) {
  const float left_motor_x =
    draw_area_min.x + POLARGRAPH_LEFT_MOTOR_X_OFFSET_MM;
  const float left_motor_y =
    draw_area_max.y + POLARGRAPH_LEFT_MOTOR_Y_OFFSET_MM;
  const float right_motor_x =
    draw_area_max.x + POLARGRAPH_RIGHT_MOTOR_X_OFFSET_MM;
  const float right_motor_y =
    draw_area_max.y + POLARGRAPH_RIGHT_MOTOR_Y_OFFSET_MM;

  const float left_belt_length =
    HYPOT(raw.x - left_motor_x, raw.y - left_motor_y);
  const float right_belt_length =
    HYPOT(raw.x - right_motor_x, raw.y - right_motor_y);

  delta.set(left_belt_length, right_belt_length, raw.z);
}'''
text = replace_once(text, old, new, label="polargraph motor offsets")
write(path, text)

# ESP32 HAL hooks
path = "Marlin/src/HAL/ESP32/HAL.cpp"
text = read(path)
text = replace_once(
    text,
    '#include "../../inc/MarlinConfig.h"\n',
    '#include "../../inc/MarlinConfig.h"\n\n#if ENABLED(POLARGRAPH_WIFI_SERIAL)\n  #include "../../feature/polargraph_wifi_serial.h"\n#endif\n',
    label="WiFi serial include",
)
text = replace_once(
    text,
    "    server.begin();\n  #endif\n\n  // ESP32 uses a GPIO matrix",
    "    server.begin();\n  #endif\n  #if ENABLED(POLARGRAPH_WIFI_SERIAL)\n    polargraph_wifi_serial_setup();\n  #endif\n\n  // ESP32 uses a GPIO matrix",
    label="WiFi serial setup hook",
)
text = replace_once(
    text,
    "  TERN_(ESP3D_WIFISUPPORT, esp3dlib.idletask());\n}",
    "  TERN_(ESP3D_WIFISUPPORT, esp3dlib.idletask());\n  TERN_(POLARGRAPH_WIFI_SERIAL, polargraph_wifi_serial_loop());\n}",
    label="WiFi serial idle hook",
)
write(path, text)

# New WiFi feature
write("Marlin/src/feature/polargraph_wifi_serial.h", r'''#pragma once

void polargraph_wifi_serial_setup();
void polargraph_wifi_serial_loop();
''')

write("Marlin/src/feature/polargraph_wifi_serial.cpp", r'''#include "../inc/MarlinConfig.h"

#if ENABLED(POLARGRAPH_WIFI_SERIAL) && defined(ARDUINO_ARCH_ESP32)

#include <WiFi.h>
#include <cstring>
#include <strings.h>

#include "../gcode/queue.h"

static WiFiServer polargraph_server(POLARGRAPH_WIFI_TCP_PORT);
static WiFiClient polargraph_client;

static char input_line[MAX_CMD_SIZE];
static uint16_t input_length = 0;
static bool discard_until_newline = false;

static const char* skip_space(const char *line) {
  while (*line == ' ' || *line == '\t') line++;
  return line;
}

static const char* skip_optional_line_number(const char *line) {
  line = skip_space(line);
  if (*line != 'N' && *line != 'n') return line;
  line++;
  while (*line >= '0' && *line <= '9') line++;
  return skip_space(line);
}

static bool command_starts_with(const char *line, const char *token) {
  line = skip_optional_line_number(line);
  const size_t n = strlen(token);
  if (strncasecmp(line, token, n) != 0) return false;
  const char next = line[n];
  return next == '\0' || next == ' ' || next == '\t' || next == ';' || next == '*';
}

static bool is_blocked_command(const char *line) {
  return command_starts_with(line, "G28")
      || command_starts_with(line, "G29")
      || command_starts_with(line, "M500")
      || command_starts_with(line, "M501")
      || command_starts_with(line, "M502")
      || command_starts_with(line, "M997");
}

static void send_client_line(const char *text) {
  if (polargraph_client && polargraph_client.connected()) {
    polargraph_client.print(text);
    polargraph_client.print('\n');
  }
}

static void enqueue_current_line() {
  input_line[input_length] = '\0';
  if (input_length == 0) return;

  if (is_blocked_command(input_line)) {
    send_client_line("error: blocked command");
    return;
  }

  if (queue.enqueue_one(input_line))
    send_client_line("ok queued");
  else
    send_client_line("busy: queue full, resend line");
}

void polargraph_wifi_serial_setup() {
  WiFi.mode(WIFI_AP);

  const bool started = WiFi.softAP(
    POLARGRAPH_WIFI_AP_SSID,
    POLARGRAPH_WIFI_AP_PASSWORD
  );

  if (!started) {
    SERIAL_ECHOLNPGM("Polargraph WiFi AP failed");
    return;
  }

  polargraph_server.begin();
  polargraph_server.setNoDelay(true);

  SERIAL_ECHOLNPGM("Polargraph WiFi AP started");
  SERIAL_ECHOPGM("SSID: ");
  SERIAL_ECHOLNPGM(POLARGRAPH_WIFI_AP_SSID);
  SERIAL_ECHOPGM("IP: ");
  SERIAL_ECHOLN(WiFi.softAPIP());
  SERIAL_ECHOPGM("TCP port: ");
  SERIAL_ECHOLN(POLARGRAPH_WIFI_TCP_PORT);
}

void polargraph_wifi_serial_loop() {
  WiFiClient new_client = polargraph_server.available();

  if (new_client) {
    if (polargraph_client && polargraph_client.connected()) {
      new_client.println("error: another client is already connected");
      new_client.stop();
    }
    else {
      polargraph_client = new_client;
      polargraph_client.setNoDelay(true);
      polargraph_client.println("Polargraph Marlin TCP interface");
      polargraph_client.println("Send one G-code command per line");
      polargraph_client.println("Blocked: G28 G29 M500 M501 M502 M997");
      polargraph_client.println("ready");
    }
  }

  if (!polargraph_client || !polargraph_client.connected())
    return;

  while (polargraph_client.available()) {
    const char c = char(polargraph_client.read());

    if (c == '\r')
      continue;

    if (c == '\n') {
      if (!discard_until_newline)
        enqueue_current_line();
      input_length = 0;
      discard_until_newline = false;
      continue;
    }

    if (discard_until_newline)
      continue;

    if (input_length >= MAX_CMD_SIZE - 1) {
      send_client_line("error: command too long");
      discard_until_newline = true;
      input_length = 0;
      continue;
    }

    input_line[input_length++] = c;
  }
}

#endif
''')

write("ESP32_HEADLESS.md", r'''# ESP32 headless Polargraph

This branch targets a classic ESP32 DevKit with two external STEP/DIR drivers
and one pen-lift servo.

## Wiring

| Function | ESP32 GPIO |
| --- | ---: |
| Left driver STEP | 27 |
| Left driver DIR | 26 |
| Shared ENABLE | 25 |
| Right driver STEP | 33 |
| Right driver DIR | 32 |
| Servo signal | 21 |

Connect all grounds. Power the servo from a suitable external supply and share
its ground with the ESP32. Do not power the servo from the ESP32 3.3 V pin.

## Build and upload

```bash
pio run -e esp32
pio run -e esp32 -t upload
pio device monitor -b 250000
```

## WiFi TCP interface

The ESP32 starts an access point:

```text
SSID: Polargraph
Password: polargraph
IP: 192.168.4.1
TCP port: 23
```

Connect with:

```bash
nc 192.168.4.1 23
```

The TCP interface accepts one G-code command per line. It deliberately blocks
`G28`, `G29`, `M500`, `M501`, `M502`, and `M997`.

The first version returns queue acknowledgements over TCP. Detailed Marlin
responses still appear on USB serial.

## Manual calibration

There are no physical endstops. Never run `G28`.

1. Send `M18 X Y`.
2. Position the gondola manually at the marked reference point.
3. Send:

```gcode
M17 X Y
G92 X0 Y0 Z0
M114
```

After disabling the motors, treat calibration as invalid.

## First motion test

```gcode
M17 X Y
G92 X0 Y0 Z0
G91
G0 X10 F300
G0 X-10 F300
G0 Y10 F300
G0 Y-10 F300
G90
M280 P0 S90 T250
M280 P0 S30 T250
M18 X Y
```

## Geometric compensation

Tune the four `POLARGRAPH_*_MOTOR_*_OFFSET_MM` values in
`Marlin/Configuration_utils.h` after measuring the real motor-axis positions.
Use `M92 X... Y...` for independent belt-scale corrections.

For the initial build the driver type is `A4988`. Change it to `DRV8825` in
`Marlin/Configuration_utils.h` when appropriate.
''')

print("\nPatch applied. Next steps:")
print("  git add -A")
print('  git commit -m "Add ESP32 headless Polargraph WiFi TCP support"')
print("  pio run -e esp32")
