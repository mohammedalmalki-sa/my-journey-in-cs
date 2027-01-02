# CECS 217 practice adaptation of the documented input/control-flow work.
# New order arithmetic and parser are AI-assisted extensions.
# Target: MIPS32 educational simulators (MARS syscall convention).
.data
welcome:       .asciiz "==== Welcome to Campus Cafe ====\n"
menu:          .asciiz "1. Coffee    8 SAR\n2. Tea       5 SAR\n3. Sandwich 15 SAR\n4. Cookie    6 SAR\n0. Finish order\n"
item_prompt:   .asciiz "Enter item number: "
qty_prompt:    .asciiz "Enter quantity: "
bad_item_msg:  .asciiz "Invalid item. Try again.\n"
bad_qty_msg:   .asciiz "Invalid quantity. Try again.\n"
overflow_msg:  .asciiz "Order total would exceed 2147483647 SAR. Item not added.\n"
accepted_msg:  .asciiz "Order item added.\n"
total_msg:     .asciiz "\nOrder finished.\nTotal: "
sar_msg:       .asciiz " SAR\n"
.align 2
prices:        .word 8, 5, 15, 6
input_buffer:  .space 128

.text
.globl main
main:
    li    $s0, 0              # Running total, always 0..INT32_MAX.
    li    $v0, 4
    la    $a0, welcome
    syscall
    li    $v0, 4
    la    $a0, menu
    syscall

order_loop:
    li    $v0, 4
    la    $a0, item_prompt
    syscall
    jal   read_uint
    nop
    bne   $v1, $zero, bad_item
    nop
    beq   $v0, $zero, finish_order
    nop
    sltiu $t0, $v0, 5
    beq   $t0, $zero, bad_item
    nop

    # $s1 persists across the read_uint call.
    addiu $t0, $v0, -1
    sll   $t0, $t0, 2
    la    $t1, prices
    addu  $t1, $t1, $t0
    lw    $s1, 0($t1)
    li    $v0, 4
    la    $a0, qty_prompt
    syscall
    jal   read_uint
    nop
    bne   $v1, $zero, bad_quantity
    nop
    beq   $v0, $zero, bad_quantity
    nop

    # quantity <= floor((INT32_MAX - total) / price) guarantees
    # both the multiplication and the subsequent addition fit.
    li    $t0, 2147483647
    subu  $t0, $t0, $s0
    divu  $t0, $s1
    mflo  $t1
    sltu  $t2, $t1, $v0
    bne   $t2, $zero, overflow
    nop
    multu $v0, $s1
    mflo  $t0
    addu  $s0, $s0, $t0
    li    $v0, 4
    la    $a0, accepted_msg
    syscall
    j     order_loop
    nop

bad_item:
    li    $v0, 4
    la    $a0, bad_item_msg
    syscall
    j     order_loop
    nop

bad_quantity:
    li    $v0, 4
    la    $a0, bad_qty_msg
    syscall
    j     order_loop
    nop

overflow:
    li    $v0, 4
    la    $a0, overflow_msg
    syscall
    j     order_loop
    nop

finish_order:
    li    $v0, 4
    la    $a0, total_msg
    syscall
    li    $v0, 1
    move  $a0, $s0
    syscall
    li    $v0, 4
    la    $a0, sar_msg
    syscall
    li    $v0, 10
    syscall

# Leaf function: reads one MARS console line with syscall 8.
# Returns $v0 = integer 0..2147483647 and $v1 = 0 on success,
# or $v0 = 0 and $v1 = 1 on invalid input. Clobbers temporaries.
# Accepts one or more ASCII digits followed by LF, no signs/spaces.
# A missing LF (e.g. a truncated long line) is invalid.
read_uint:
    la    $a0, input_buffer
    li    $a1, 128
    li    $v0, 8
    syscall
    la    $t0, input_buffer
    li    $t1, 0              # Accumulator.
    li    $t2, 0              # Digit count.
    li    $t3, 214748364
parse_loop:
    lbu   $t4, 0($t0)
    li    $t5, 10
    beq   $t4, $t5, parse_end
    nop
    beq   $t4, $zero, parse_bad
    nop
    addiu $t4, $t4, -48
    sltiu $t5, $t4, 10
    beq   $t5, $zero, parse_bad
    nop

    # Before x = 10*x + digit, reject values beyond INT32_MAX.
    sltu  $t5, $t3, $t1
    bne   $t5, $zero, parse_bad
    nop
    bne   $t1, $t3, accumulate
    nop
    sltiu $t5, $t4, 8
    beq   $t5, $zero, parse_bad
    nop
accumulate:
    sll   $t5, $t1, 3
    sll   $t6, $t1, 1
    addu  $t1, $t5, $t6
    addu  $t1, $t1, $t4
    addiu $t2, $t2, 1
    addiu $t0, $t0, 1
    j     parse_loop
    nop
parse_end:
    beq   $t2, $zero, parse_bad
    nop
    move  $v0, $t1
    li    $v1, 0
    jr    $ra
    nop
parse_bad:
    li    $v0, 0
    li    $v1, 1
    jr    $ra
    nop
