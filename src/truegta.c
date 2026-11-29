/* True-GTA payload: applies the chosen patches to GTA VI (PPSA38500 v01.002.001).
 *
 * Send it before or after starting the game. It waits for the game, then for gameplay (the
 * patches touch game code that must not change during a load), applies every patch that is on
 * in CONFIG_PATH, shows a notification and exits. A patch is only written where the game still
 * has the stock bytes; caves go in before the hooks that jump into them.
 */
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "game.h"
#include "livecode.h"
#include "patches.h"

#define CONFIG_DIR "/data/true-gta"
#define CONFIG_PATH CONFIG_DIR "/truegta.txt"
#define POLL_S 1
#define LINE_MAX_BYTES 512   /* longest patch line (a cave) */

/* Input action table (relative to the eboot base): the move action is active only in gameplay,
 * not in menus or loading screens. Same probe as ps5repl's `state`. */
#define ACTION_TABLE_OFFSET 0xD7B30ECUL
#define ACTION_COUNT 699
#define ACTION_SIZE 0x160
#define ACTION_ID_AT 0x128
#define ACTION_FLAGS_AT 0x158
#define ACTIVE_BIT 2
#define MOVE_UP_ONLY_INDEX 249
#define MOVE_UP_ONLY_HASH 0x8FD015D8u

typedef struct notify_request {
  char reserved[45];
  char message[3075];
} notify_request_t;
int sceKernelSendNotificationRequest(int, notify_request_t *, size_t, int);

static int g_on[GROUP_COUNT];

static void
notify(const char *fmt, ...) {
  notify_request_t req;
  memset(&req, 0, sizeof(req));
  va_list ap;
  va_start(ap, fmt);
  vsnprintf(req.message, sizeof(req.message), fmt, ap);
  va_end(ap);
  sceKernelSendNotificationRequest(0, &req, sizeof(req), 0);
}

static void
write_default_config(void) {
  mkdir(CONFIG_DIR, 0777);
  FILE *f = fopen(CONFIG_PATH, "w");
  if (!f) {
    return;
  }
  for (int i = 0; i < GROUP_COUNT; i++) {
    fprintf(f, "%s=%d\n", g_groups[i].name, g_groups[i].on_by_default);
  }
  fclose(f);
}

/* "<patch name>=<0|1>" per line; unknown names and malformed lines are ignored. */
static void
load_config(void) {
  for (int i = 0; i < GROUP_COUNT; i++) {
    g_on[i] = g_groups[i].on_by_default;
  }
  FILE *f = fopen(CONFIG_PATH, "r");
  if (!f) {
    write_default_config();
    return;
  }
  char line[256];
  while (fgets(line, sizeof(line), f)) {
    char *eq = strchr(line, '=');
    if (!eq) {
      continue;
    }
    *eq = 0;
    for (int i = 0; i < GROUP_COUNT; i++) {
      if (strcmp(line, g_groups[i].name) == 0) {
        g_on[i] = eq[1] == '1';
      }
    }
  }
  fclose(f);
}

static int
in_gameplay(uint64_t base) {
  uint8_t table[12];
  if (target_read(base + ACTION_TABLE_OFFSET, table, sizeof(table)) != 0) {
    return 0;
  }
  uint32_t count, id, flags;
  uint64_t array;
  memcpy(&count, table, sizeof(count));
  memcpy(&array, table + 4, sizeof(array));
  if (count != ACTION_COUNT || array == 0) {
    return 0;
  }
  uint64_t action = array + (uint64_t)MOVE_UP_ONLY_INDEX * ACTION_SIZE;
  if (target_read(action + ACTION_ID_AT, &id, sizeof(id)) != 0 ||
      target_read(action + ACTION_FLAGS_AT, &flags, sizeof(flags)) != 0) {
    return 0;
  }
  return id == MOVE_UP_ONLY_HASH && (flags & ACTIVE_BIT) != 0;
}

/* The eboot base once the game is in gameplay. */
static uint64_t
wait_for_gameplay(void) {
  for (;;) {
    uint64_t base = target_base();
    if (base && in_gameplay(base)) {
      return base;
    }
    sleep(POLL_S);
  }
}

static int
hex_bytes(const char *hex, uint8_t *out, size_t n) {
  for (size_t i = 0; i < n; i++) {
    unsigned v;
    if (sscanf(hex + 2 * i, "%2x", &v) != 1) {
      return -1;
    }
    out[i] = (uint8_t)v;
  }
  return 0;
}

/* A cave's stock bytes are all zero: unused space nothing jumps into until its hooks are on. */
static int
is_cave(const struct pline *l) {
  for (uint32_t i = 0; i < 2 * l->n; i++) {
    if (l->stock[i] != '0') {
      return 0;
    }
  }
  return 1;
}

typedef enum { LINE_STOCK, LINE_PATCHED, LINE_OTHER } LineState;

static LineState
line_state(uint64_t base, const struct pline *l) {
  uint8_t now[LINE_MAX_BYTES], stock[LINE_MAX_BYTES], patched[LINE_MAX_BYTES];
  if (l->n > LINE_MAX_BYTES || target_read(base + l->addr, now, l->n) != 0 ||
      hex_bytes(l->stock, stock, l->n) || hex_bytes(l->patched, patched, l->n)) {
    return LINE_OTHER;
  }
  if (memcmp(now, patched, l->n) == 0) {
    return LINE_PATCHED;
  }
  return memcmp(now, stock, l->n) == 0 ? LINE_STOCK : LINE_OTHER;
}

static int
write_line(uint64_t base, const struct pline *l, int live) {
  uint8_t patched[LINE_MAX_BYTES];
  if (hex_bytes(l->patched, patched, l->n)) {
    return -1;
  }
  return live ? write_live_code(base + l->addr, patched, l->n) : target_write(base + l->addr, patched, l->n);
}

/* 0 applied, -1 the game's code there is not the stock code (other mod or game version). */
static int
apply_group(uint64_t base, const struct pgroup *g) {
  for (int i = 0; i < g->n; i++) {
    if (line_state(base, &g->lines[i]) == LINE_OTHER) {
      return -1;
    }
  }
  for (int pass = 0; pass < 2; pass++) {   /* caves first, then the hooks into them */
    for (int i = 0; i < g->n; i++) {
      const struct pline *l = &g->lines[i];
      if (is_cave(l) != (pass == 0) || line_state(base, l) == LINE_PATCHED) {
        continue;
      }
      if (write_line(base, l, pass == 1) != 0) {
        return -1;
      }
    }
  }
  return 0;
}

int
main(void) {
  load_config();
  notify("True-GTA: waiting for gameplay");
  uint64_t base = wait_for_gameplay();
  char report[512] = "True-GTA:";
  for (int i = 0; i < GROUP_COUNT; i++) {
    if (!g_on[i]) {
      continue;
    }
    int ok = apply_group(base, &g_groups[i]) == 0;
    size_t used = strlen(report);
    snprintf(report + used, sizeof(report) - used, "\n%s %s", g_groups[i].name, ok ? "on" : "SKIPPED (code changed)");
  }
  notify("%s", report);
  return 0;
}
