/* The game process and its memory (target.c, kmem.c). */
#ifndef GAME_H
#define GAME_H
#include <stddef.h>
#include <stdint.h>
#include <sys/types.h>

/* GTA VI's process, re-found by title after it restarts; -1 when it is not running. */
pid_t target_pid(void);
/* Load address of its eboot; 0 when it is not running. */
uint64_t target_base(void);
int target_read(uint64_t addr, void *buf, size_t len);
/* Writes through the page tables, ignoring page protection. */
int target_write(uint64_t addr, const void *buf, size_t len);
/* One 8-byte store at an 8-aligned addr: other threads see the old or the new qword, never a
 * mix (x86 aligned stores are atomic). For live code. */
int target_store_qword(uint64_t addr, uint64_t value);
/* Physical address the target's page tables map addr to; (unsigned long)-1 if unmapped. */
unsigned long target_phys(uint64_t addr);
#endif
