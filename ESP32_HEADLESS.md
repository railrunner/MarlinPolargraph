# ESP32 headless Polargraph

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
