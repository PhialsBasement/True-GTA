# Build: make   (needs the ps5-payload-sdk, https://github.com/ps5-payload-dev/sdk)
PS5_PAYLOAD_SDK ?= $(HOME)/.local/opt/ps5-payload-sdk
include $(PS5_PAYLOAD_SDK)/toolchain/prospero.mk

ELF := true-gta.elf
SRCS := truegta.c livecode.c target.c kmem.c
CFLAGS := -Wall -Wextra -Werror -O2

all: $(ELF)

$(ELF): $(SRCS) game.h livecode.h patches.h
	$(CC) $(CFLAGS) -o $@ $(SRCS) -lkernel_sys

clean:
	rm -f $(ELF)
