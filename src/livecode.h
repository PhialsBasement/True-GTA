#ifndef LIVECODE_H
#define LIVECODE_H
#include <stddef.h>
#include <stdint.h>

/* Writes n bytes of code at addr in the game while it runs: no thread ever executes a half
 * written instruction. Returns 0 on success. */
int write_live_code(uint64_t addr, const uint8_t *code, size_t n);
#endif
