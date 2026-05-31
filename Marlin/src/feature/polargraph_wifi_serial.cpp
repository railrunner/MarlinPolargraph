#include "../inc/MarlinConfig.h"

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
