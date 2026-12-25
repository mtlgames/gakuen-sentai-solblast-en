; Proportional text for SLPS_018.52 (docs/re/vwf.md). Assembled by tools/vwf.py, which appends the font, the pair table and the
; string pool. BODY runs in free RAM; BOOT is the entry point: it copies BODY there before the game clears its variables.
;
; A text character is two bytes. Lead 0xEB-0xF8: a pair of glyphs of our font. Lead 0xF9: go to pixel (trail - 0x40) * 2.
; Every other lead: a BIOS kanji, 16 px wide, as in the original. Inline commands (R, E, S, ...) are unchanged.
; The assembler warns about load delays only in straight-line code: every load here has its nop, also before a jump target.

.psx
.include "work/asm/layout.inc"      ; EXE_IN, EXE_OUT, BOOT, BOOT_BIN, BODY, BODY_BIN, BODY_SIZE, ADV, GLYPHS, PAIRS, MOVES, SAVE_TEXT

BUF         equ 0x801785C0          ; the raster buffer every text routine shares
WIDTHS      equ 0x80188788          ; six row sprites of 0x24 bytes, two a row: width in px
STRIP       equ 144                 ; a text box row is two strips: the right one is stored 16 lines under the left one
BOXWIDTH    equ 288
PORTRAIT    equ 48                  ; text starts here beside a portrait
UPLOAD      equ 0x20                ; gp offsets: the raster is finished, upload it
PORTRAITF   equ 0x30
ROW         equ 0x28                ; reveal: row, text position, delay counter
RPOS        equ 0x2E
DELAY       equ 0x40
BUSY        equ 0x38                ; raster: running, row, pen (the original's column), text position
RROW        equ 0x3A
PEN         equ 0x3C
POS         equ 0x3E
RTEXT       equ 0x304               ; text of the reveal, text of the raster
TEXT        equ 0x308
LOADIMAGE   equ 0x8008FEF8
KANJI       equ 0x8001F884          ; a0 text -> BIOS glyph (15 rows of 2 bytes) or -1
GAMESTART   equ 0x8008E054

; ---------------------------------------------------------------------------------------------------------------- hooks
.open EXE_IN, EXE_OUT, 0x8000F800

.org 0x8001E73C                     ; box start: the pen is in pixels
    andi    v1, v1, PORTRAIT
.org 0x8001E74C
    j       raster
    nop
.org 0x8001F488                     ; box reveal, one character
    j       reveal
    nop
.org 0x8001FAF4
    j       battle_list
    nop
.org 0x8001FC60
    j       save_menu
    nop
.org 0x8001FE40
    j       credits
    nop
.org 0x80072FA4                     ; battle move list: records of MOVE_SIZE bytes in MOVES (Karin's own follow the others)
    sll     a0, v0, MOVE_SHIFT
    nop
    nop
    nop
    lui     v0, hi(MOVES_KARIN)
    addiu   v0, v0, lo(MOVES_KARIN)
.org 0x80072FE8
    sll     a0, v0, MOVE_SHIFT
    nop
    nop
    nop
    lui     v0, hi(MOVES)
    addiu   v0, v0, lo(MOVES)
.close

; ----------------------------------------------------------------------------------------------------------------- boot
.create BOOT_BIN, BOOT
    la      t0, BOOT + BOOT_SIZE    ; BODY follows this stub in the file
    la      t1, BODY
    la      t2, BODY + BODY_SIZE
@@copy:
    lw      t3, 0(t0)
    addiu   t0, t0, 4
    sw      t3, 0(t1)
    addiu   t1, t1, 4
    sltu    t3, t1, t2
    bnez    t3, @@copy
    nop
    addiu   sp, sp, -0x18
    sw      ra, 0x10(sp)
    li      t2, 0xA0                ; FlushCache
    jalr    t2
    li      t1, 0x44
    lw      ra, 0x10(sp)
    addiu   sp, sp, 0x18
    j       GAMESTART
    nop
.if org() > BOOT + BOOT_SIZE
    .error "boot stub too long"
.endif
.fill BOOT + BOOT_SIZE - org(), 0
.close

; ----------------------------------------------------------------------------------------------------------------- body
.create BODY_BIN, BODY

; a0 text, a1 pen -> v0 pen after the character. Uses t0-t3. Keeps a0, a1.
advance:
    lbu     t0, 0(a0)
    lbu     t1, 1(a0)
    li      t2, 0xF9
    beq     t0, t2, @@tab
    addiu   t0, t0, -0xEB
    sltiu   t2, t0, 14              ; unsigned: leads under 0xEB wrap to big numbers
    beqz    t2, @@done
    addiu   v0, a1, 16
    sll     t2, t0, 1               ; pair = lead * 192 + trail - 0x40
    addu    t2, t2, t0
    sll     t2, t2, 6
    addu    t2, t2, t1
    addiu   t2, t2, -0x40
    sll     t2, t2, 1
    li      t3, PAIRS
    addu    t3, t3, t2
    lbu     t0, 0(t3)
    lbu     t1, 1(t3)
    li      t3, ADV
    addu    t0, t0, t3
    addu    t1, t1, t3
    lbu     t0, 0(t0)
    lbu     t1, 0(t1)
    addu    v0, a1, t0
    jr      ra
    addu    v0, v0, t1
@@tab:
    addiu   t1, t1, -0x40
    sll     v0, t1, 1
    slt     t2, v0, a1
    beqz    t2, @@done
    nop
    move    v0, a1
@@done:
    jr      ra
    nop

; Draw one character. a0 text, a1 pen, a2 address of the row's first line, a3 mode: 0 text box, 1 credits, 2 8-bit list.
draw:
    addiu   sp, sp, -0x28
    sw      ra, 0x20(sp)
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sw      s3, 0x1C(sp)
    move    s1, a1
    move    s2, a2
    move    s3, a3
    lbu     t0, 0(a0)
    lbu     t1, 1(a0)
    li      t2, 0xF9
    beq     t0, t2, @@out
    addiu   t0, t0, -0xEB
    sltiu   t2, t0, 14
    beqz    t2, @@kanji
    nop
    sll     t2, t0, 1
    addu    t2, t2, t0
    sll     t2, t2, 6
    addu    t2, t2, t1
    addiu   t2, t2, -0x40
    sll     t2, t2, 1
    li      s0, PAIRS
    addu    s0, s0, t2
    lbu     t0, 0(s0)
    lbu     s0, 1(s0)               ; the second glyph
    li      t3, ADV
    addu    t3, t3, t0
    lbu     t3, 0(t3)
    sll     t0, t0, 5
    li      a0, GLYPHS
    addu    a0, a0, t0
    addu    t3, t3, s1              ; its pen
    sw      t3, 0x24(sp)
    jal     blit
    li      v1, 16
    lw      a1, 0x24(sp)
    move    a2, s2
    move    a3, s3
    sll     t0, s0, 5
    li      a0, GLYPHS
    addu    a0, a0, t0
    b       @@blit
    li      v1, 16
@@kanji:
    jal     KANJI
    nop
    li      t0, -1
    beq     v0, t0, @@out           ; no such kanji: a gap
    move    a0, v0
    move    a1, s1
    move    a2, s2
    move    a3, s3
    li      v1, 15
@@blit:
    jal     blit
    nop
@@out:
    lw      ra, 0x20(sp)
    lw      s0, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    lw      s3, 0x1C(sp)
    jr      ra
    addiu   sp, sp, 0x28

; a0 glyph (2 bytes a line, leftmost pixel in the first byte's top bit), a1 x, a2 address of the first line, a3 mode, v1 lines.
; Sets pixels to 1 and leaves the others alone. Leaf; uses t0-t9, a0, a2, v0, v1.
blit:
    li      t8, 72                  ; bytes a line, pixels a line
    beqz    a3, @@line
    li      t9, BOXWIDTH
    li      t8, 128
    li      t9, 256
    li      t0, 1
    beq     a3, t0, @@line
    nop
    li      t8, 256
@@line:
    lbu     t0, 0(a0)
    lbu     t1, 1(a0)
    addiu   a0, a0, 2
    sll     t0, t0, 24
    sll     t1, t1, 16
    or      t0, t0, t1              ; pixels, next one in the sign bit
    move    t2, a1
@@pixel:
    beqz    t0, @@next
    nop
    bgez    t0, @@skip
    sltu    t3, t2, t9
    beqz    t3, @@skip              ; right of the buffer's row
    li      t3, 2
    beq     a3, t3, @@byte
    addu    t5, a2, t2
    move    t4, t2
    bnez    a3, @@nibble
    move    t5, a2
    sltiu   t3, t2, STRIP
    bnez    t3, @@nibble
    nop
    addiu   t4, t2, -STRIP
    addiu   t5, a2, 16 * 72
@@nibble:
    srl     t3, t4, 1
    addu    t5, t5, t3
    andi    t4, t4, 1
    sll     t4, t4, 2
    li      t3, 1
    sllv    t3, t3, t4
    lbu     t4, 0(t5)
    nop
    or      t4, t4, t3
    b       @@skip
    sb      t4, 0(t5)
@@byte:
    li      t4, 1
    sb      t4, 0(t5)
@@skip:
    sll     t0, t0, 1
    b       @@pixel
    addiu   t2, t2, 1
@@next:
    addiu   v1, v1, -1
    bnez    v1, @@line
    addu    a2, a2, t8
    jr      ra
    nop

; a0 bytes to clear at BUF (a multiple of 4). Uses t0, t1.
clear:
    li      t0, BUF
    addu    t1, t0, a0
@@loop:
    sw      zero, 0(t0)
    addiu   t0, t0, 4
    bne     t0, t1, @@loop
    nop
    jr      ra
    nop

; Replaces 0x8001E74C, called every frame: up to 9 characters of the open box into BUF.
raster:
    lh      t0, BUSY(gp)
    li      t1, 1
    beq     t0, t1, @@busy
    nop
    jr      ra
    nop
@@busy:
    addiu   sp, sp, -0x28
    sw      ra, 0x20(sp)
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    lh      t0, POS(gp)
    li      s1, 9                   ; characters left this frame
    bnez    t0, @@next
    nop
    jal     clear                   ; a new box: the last one's pixels go
    li      a0, 72 * 256
@@next:
    lh      t0, POS(gp)
    lw      s0, TEXT(gp)
    nop
    addu    s0, s0, t0              ; s0 = the character
    lbu     t0, 0(s0)
    li      t2, 1                   ; bytes of the command
    sltiu   t1, t0, 0x81            ; wide: 0x81-0x9F, 0xE0-
    bnez    t1, @@command
    sltiu   t1, t0, 0xA0
    bnez    t1, @@wide
    sltiu   t1, t0, 0xE0
    bnez    t1, @@step              ; half-width kana: skipped, as in the original
    nop
@@wide:
    beqz    s1, @@out
    addiu   s1, s1, -1
    lhu     a1, PEN(gp)
    jal     advance
    move    a0, s0
    sltiu   t0, v0, BOXWIDTH + 1
    bnez    t0, @@fits
    move    s2, v0
    jal     newrow
    nop
    bnez    v0, @@finish
    nop
    lhu     a1, PEN(gp)
    jal     advance
    move    a0, s0
    move    s2, v0
@@fits:
    lh      t0, RROW(gp)
    lhu     a1, PEN(gp)
    sll     t1, t0, 3               ; a row is 32 lines of 72 bytes: 0x900
    addu    t1, t1, t0
    sll     t1, t1, 8
    li      a2, BUF
    addu    a2, a2, t1
    move    a0, s0
    jal     draw
    move    a3, zero
    sh      s2, PEN(gp)
    b       @@step
    li      t2, 2
@@command:
    li      t1, 'E'
    beq     t0, t1, @@finish
    li      t1, 'R'
    beq     t0, t1, @@row
    li      t1, 'C'
    beq     t0, t1, @@step
    li      t2, 4
    li      t1, 'V'
    beq     t0, t1, @@step
    li      t2, 7
    li      t1, 'W'
    beq     t0, t1, @@step
    li      t2, 3
    li      t1, 'S'
    beq     t0, t1, @@step
    li      t2, 2
    li      t1, 'M'
    beq     t0, t1, @@step
    nop
    b       @@step
    li      t2, 1
@@row:
    jal     newrow
    nop
    bnez    v0, @@finish
    li      t2, 1
@@step:
    lhu     t0, POS(gp)
    nop
    addu    t0, t0, t2
    b       @@next
    sh      t0, POS(gp)
@@finish:
    li      t0, 1
    sh      zero, BUSY(gp)
    sh      t0, UPLOAD(gp)
@@out:
    lw      ra, 0x20(sp)
    lw      s0, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    jr      ra
    addiu   sp, sp, 0x28

; Next raster row; v0 = 1 when the box is full (8 rows). Uses t0, t1.
newrow:
    lw      t0, PORTRAITF(gp)
    lhu     t1, RROW(gp)
    beqz    t0, @@set
    move    v0, zero
    li      v0, PORTRAIT
@@set:
    sh      v0, PEN(gp)
    addiu   t1, t1, 1
    sh      t1, RROW(gp)
    slti    v0, t1, 8
    jr      ra
    xori    v0, v0, 1

; Replaces the one-character branch of 0x8001ED48: widen the row's two sprites by the character's own width.
reveal:
    lh      t0, RPOS(gp)
    lw      a0, RTEXT(gp)
    sw      zero, DELAY(gp)
    addu    a0, a0, t0
    addiu   t0, t0, 2
    sh      t0, RPOS(gp)
    lw      t8, PORTRAITF(gp)
    lh      t9, ROW(gp)
    beqz    t8, @@start
    nop
    li      t8, PORTRAIT            ; t8 = where a row starts, t9 = row
@@start:
    jal     rowsprites
    nop
    lhu     t4, 0(a2)
    lhu     t5, 0x24(a2)
    addu    a1, t8, t4
    jal     advance
    addu    a1, a1, t5
    sltiu   t0, v0, BOXWIDTH + 1
    bnez    t0, @@set
    addiu   t9, t9, 1               ; the row is full: next one
    sh      t9, ROW(gp)
    slti    t0, t9, 3
    bnez    t0, @@fresh
    nop
    li      t0, WIDTHS              ; scroll: rows 2 and 3 move up a slot, the text under them two strips
    lhu     t1, 0x48(t0)
    lhu     t2, 0x6C(t0)
    sh      t1, 0(t0)
    sh      t2, 0x24(t0)
    lhu     t1, 0x90(t0)
    lhu     t2, 0xB4(t0)
    sh      t1, 0x48(t0)
    sh      t2, 0x6C(t0)
    addiu   t1, t0, 6 * 0x24
@@scroll:
    lbu     t2, 7(t0)
    addiu   t0, t0, 0x24
    addiu   t2, t2, 0x20
    bne     t0, t1, @@scroll
    sb      t2, 7 - 0x24(t0)
@@fresh:
    jal     rowsprites
    nop
    jal     advance
    move    a1, t8
@@set:
    subu    v0, v0, t8              ; px shown of this row; the left strip takes the first ones
    li      t0, STRIP
    subu    t0, t0, t8
    slt     t1, v0, t0
    beqz    t1, @@both
    subu    t2, v0, t0
    move    t0, v0
    move    t2, zero
@@both:
    sh      t0, 0(a2)
    j       0x8001F730
    sh      t2, 0x24(a2)

; t9 row -> a2 its left sprite's width: the row shown last is always the third. Uses t0, t1.
rowsprites:
    slti    t0, t9, 3
    bnez    t0, @@have
    move    t1, t9
    li      t1, 2
@@have:
    sll     t0, t1, 3               ; 0x48 a row
    addu    t0, t0, t1
    sll     t0, t0, 3
    li      a2, WIDTHS
    jr      ra
    addu    a2, a2, t0

; Pages drawn in one go: a0 text, a1 mode (1, 2), a2 rows. A row is 256 px and ends at R or when it is full.
page:
    addiu   sp, sp, -0x30
    sw      ra, 0x28(sp)
    sw      s0, 0x10(sp)
    sw      s1, 0x14(sp)
    sw      s2, 0x18(sp)
    sw      s3, 0x1C(sp)
    sw      s4, 0x20(sp)
    sw      s5, 0x24(sp)
    move    s0, a0
    move    s1, a1
    move    s2, a2                  ; rows left
    li      s3, BUF
    move    s4, zero                ; pen
    sll     a0, a2, 10              ; 16 lines of 128 bytes a row, twice that in 8 bit
    jal     clear
    sllv    a0, a0, a1
@@next:
    lbu     t0, 0(s0)
    li      t1, 'E'
    beq     t0, t1, @@out
    li      t1, 'R'
    beq     t0, t1, @@row
    addiu   s0, s0, 1
    addiu   s0, s0, -1
    move    a0, s0
    jal     advance
    move    a1, s4
    sltiu   t0, v0, 257
    bnez    t0, @@draw
    move    s5, v0
    b       @@row                   ; full: the same character again on the next row
    nop
@@draw:
    move    a0, s0
    move    a1, s4
    move    a2, s3
    jal     draw
    move    a3, s1
    move    s4, s5
    b       @@next
    addiu   s0, s0, 2
@@row:
    move    s4, zero
    li      t0, 16 * 128
    addiu   t1, s1, -1
    sllv    t0, t0, t1
    addiu   s2, s2, -1
    bnez    s2, @@next
    addu    s3, s3, t0
@@out:
    lw      ra, 0x28(sp)
    lw      s0, 0x10(sp)
    lw      s1, 0x14(sp)
    lw      s2, 0x18(sp)
    lw      s3, 0x1C(sp)
    lw      s4, 0x20(sp)
    lw      s5, 0x24(sp)
    jr      ra
    addiu   sp, sp, 0x30

credits:                            ; a0 page: replaces 0x8001FE40 (the caller uploads)
    sll     a0, a0, 16
    sra     a0, a0, 14
    li      t0, 0x800AEE38
    addu    t0, t0, a0
    lw      a0, 0(t0)
    li      a1, 1
    j       page
    li      a2, 16

battle_list:                        ; a0 text: replaces 0x8001FAF4
    li      a2, 2
    li      a3, rect_battle
    b       page_to_vram
    nop
save_menu:                          ; replaces 0x8001FC60 (a0 = the game's copy of 150 bytes: not used)
    li      a0, SAVE_TEXT
    li      a2, 5
    li      a3, rect_save
page_to_vram:
    addiu   sp, sp, -0x20
    sw      ra, 0x18(sp)
    sw      a3, 0x14(sp)
    jal     page
    li      a1, 2
    lw      a0, 0x14(sp)
    li      a1, BUF
    jal     LOADIMAGE
    nop
    lw      ra, 0x18(sp)
    addiu   sp, sp, 0x20
    jr      ra
    nop

.align 4
rect_battle:
    .halfword 0x180, 0xE0, 0x80, 0x20
rect_save:
    .halfword 0x300, 0x100, 0x80, 0x50

.if org() > ADV
    .error "code runs into the font"
.endif
.close
