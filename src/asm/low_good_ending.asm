; Force the "low good" ending when Mendez was killed (GTA VI PPSA38500 v01.002.001).
;
; At mission start, billionairefinale sets its ending bits from three script natives:
; low relationship if RELATIONSHIP_LOW() is true, good temperament if
; TEMPERAMENT_TIER(jason) >= 5 and TEMPERAMENT_TIER(lucia) >= 5. With the Brian route
; (Mendez killed), low + good takes the "low good" branch (Jason runs, Lucia takes Danica's
; deal). The Mendez route is decided before these bits and ignores them.
; Two hooks, each a jmp over the handler's first instructions (push rbp; mov rbp, rsp;
; push rbx; push rax):
; * RELATIONSHIP_LOW -> returns 1.
; * TEMPERAMENT_TIER -> returns 5 for Jason and Lucia; other peds get the real tier.
; A handler called with argc < 0 (the game's self-identification probe) runs unchanged.
; Addresses are IDA addresses (image base 0); AT() makes every reference RIP-relative.
;
; Build: nasm -f bin low_good_ending.asm -o low_good_ending.bin

BITS 64
DEFAULT REL

CAVE        equ 0x8F6B500       ; unused space after the game's code
ORG CAVE
%define AT(x) ($$ + (x) - CAVE)

RELATIONSHIP_LOW equ 0x6CB19C0  ; native handler (ctx*): bool, byte [relationship + 0x190]
TEMPERAMENT_TIER equ 0x6CB1750  ; native handler (ctx*): tier of the ped named by arg 0 (u32 hash)
PROLOGUE_LEN     equ 6          ; push rbp; mov rbp, rsp; push rbx; push rax
CTX_ARGS         equ 0x00       ; native context: args pointer
CTX_RESULT       equ 0x08       ; native context: result pointer
CTX_ARGC         equ 0x10       ; native context: argc (negative = self-identification probe)
JASON            equ 0x257E5BAC ; the name hash billionairefinale passes for Jason
LUCIA            equ 0x2FE5AF54 ; ... and for Lucia
GOOD_TIER        equ 5          ; the script's threshold for good temperament

; Entry points at fixed offsets, so the hooks need no label addresses: +0, +5.
    jmp near relationship_wrap  ; from RELATIONSHIP_LOW
    jmp near temperament_wrap   ; from TEMPERAMENT_TIER

relationship_wrap:
    cmp dword [rdi + CTX_ARGC], 0
    jl relationship_original
    mov rax, [rdi + CTX_RESULT]
    mov qword [rax], 1
    ret
relationship_original:
    push rbp
    mov rbp, rsp
    push rbx
    push rax
    jmp AT(RELATIONSHIP_LOW + PROLOGUE_LEN)

temperament_wrap:
    cmp dword [rdi + CTX_ARGC], 0
    jl temperament_original
    mov rax, [rdi + CTX_ARGS]
    mov eax, [rax]
    cmp eax, JASON
    je good_tier
    cmp eax, LUCIA
    jne temperament_original
good_tier:
    mov rax, [rdi + CTX_RESULT]
    mov qword [rax], GOOD_TIER
    ret
temperament_original:
    push rbp
    mov rbp, rsp
    push rbx
    push rax
    jmp AT(TEMPERAMENT_TIER + PROLOGUE_LEN)
