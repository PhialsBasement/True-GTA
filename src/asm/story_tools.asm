; Story tools (GTA VI PPSA38500 v01.002.001): the character you play always has the key cloner,
; slim jim, dye pack jammer, tracker jammer, cut-off tool and snap gun.
;
; Hooks the cheat-input handler (CHEAT_INPUT, a job the game runs every frame) with a jmp over
; its first instructions (push rbp; mov rbp, rsp; push r15). Every CHECK_EVERY calls it looks at
; the player ped's inventory and adds each tool it has none of, the way pickups add items. Adds
; are queued and land a moment later; checking only every few seconds keeps a tool from being
; added twice. Switching character switches inventory, so both characters get the tools.
; The tool hashes are immediates: the cave lies in the game's code pages, which are
; execute-only, so it must not read a table from itself.
; Addresses are IDA addresses (image base 0); AT() makes every reference RIP-relative.
;
; Build: nasm -f bin story_tools.asm -o story_tools.bin

BITS 64
DEFAULT REL

CAVE        equ 0x8F6B700       ; unused space after the game's code
ORG CAVE
%define AT(x) ($$ + (x) - CAVE)

CHEAT_INPUT equ 0x6AAC730       ; void CheatInput(void)
PROLOGUE_LEN equ 6              ; push rbp; mov rbp, rsp; push r15
CALLS       equ 0xDC86F60       ; writable, unreferenced: u32 call counter
CHECK_EVERY equ 256             ; calls between checks (power of two; about 8 s at 30 calls/s)
PLAYER_PED  equ 0xDCDBCB0       ; CPed* of the player
PED_ENTITY  equ 0x9C            ; ped: entity id
PED_COMP38  equ 0x1ADFF60       ; component* (u32 entity id); +COMP_INV = the inventory
COMP_INV    equ 0x18
INV_QUERY   equ 0x190           ; inventory: what ITEM_COUNT reads
INV_QUERY2  equ 0x198           ; inventory: the object items are added through
ITEM_COUNT  equ 0x434A90        ; u32 ItemCount(inventory + INV_QUERY, u32 hash)
INV_ADD     equ 0x36FC1E0       ; AddItemsByHash(int* out, query2, u32 hash, i64 count, u32 reason, u8 flag)
ADD_REASON  equ 0xBC9403C8      ; the reason pickups add items with

; Adds tool %1 (item hash) if the inventory in r12 has none.
%macro ENSURE 1
    mov ebx, %1
    call ensure_tool
%endmacro

wrap:
    inc dword [AT(CALLS)]
    test dword [AT(CALLS)], CHECK_EVERY - 1
    jnz original
    push rbx                    ; 3 pushes after the return address, then 16 bytes for
    push r12                    ; AddItemsByHash's out: rsp 16-aligned for the calls
    push r13
    sub rsp, 16
    mov rax, [AT(PLAYER_PED)]
    test rax, rax
    jz .done
    mov edi, [rax + PED_ENTITY]
    call AT(PED_COMP38)
    test rax, rax
    jz .done
    mov r12, [rax + COMP_INV]
    test r12, r12
    jz .done
    cmp qword [r12 + INV_QUERY2], 0
    je .done
    ENSURE 0x80718941           ; tool_key_cloner
    ENSURE 0xB1A3C751           ; tool_slim_jim
    ENSURE 0x8642D967           ; tool_dyepack_jammer
    ENSURE 0x311B5B76           ; tool_tracker_jammer
    ENSURE 0x4585125A           ; tool_cutoff_tool
    ENSURE 0xEE916660           ; tool_snap_gun
.done:
    add rsp, 16
    pop r13
    pop r12
    pop rbx
original:                       ; the handler's first instructions, then the rest of it
    push rbp
    mov rbp, rsp
    push r15
    jmp AT(CHEAT_INPUT + PROLOGUE_LEN)

; In: ebx = item hash, r12 = inventory; [rsp + 8] = 16 free bytes in wrap's frame.
; Called with rsp 8 mod 16, so it pushes once before its own calls.
ensure_tool:
    push r13
    lea rdi, [r12 + INV_QUERY]
    mov esi, ebx
    call AT(ITEM_COUNT)
    test eax, eax
    jnz .have
    lea rdi, [rsp + 16]         ; out, in wrap's 16 free bytes
    mov rsi, [r12 + INV_QUERY2]
    mov edx, ebx
    mov ecx, 1                  ; count
    mov r8d, ADD_REASON
    xor r9d, r9d                ; flag
    call AT(INV_ADD)
.have:
    pop r13
    ret
