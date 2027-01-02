# Review and verification

## Original source scope

The provided `Team5_CampusCafe.asm` excerpt contains the menu, prompts, signed integer input, item range checks, quantity positivity check, and retry branches. It ends after the invalid-quantity branch. It references `process_order` and `finish_order`, neither of which is defined in that excerpt. The original file therefore cannot assemble on its own. This does not establish a defect in the complete team submission, which was not available for this review.

The group file is not republished. The new implementation is an AI-assisted study extension of the documented contribution; the missing calculation/finish logic is newly implemented, not recovered from other team members.

## Changes

| Finding in available excerpt | Portfolio adaptation |
| --- | --- |
| Missing order processing and exit labels | Implemented price lookup, checked calculation, total display and exit |
| Menu lacks an ending newline; inconsistent prompt/messages | Standardized formatting and corrected spelling |
| Integer input depends on simulator syscall 5 behavior for malformed input | Added bounded line parser with explicit digit/range validation; targets MARS |
| No arithmetic shown | Checked 32-bit bounds before computing price × quantity and adding |
| No executable tests supplied | Added a restricted assembly source model, independent reference and optional MARS integration |
| Branch delay-slot behavior unspecified | Explicit NOP after control transfers |

The parser accepts 1–126 digits followed by LF, with values from 0 to 2147483647; item 0 finishes the order and quantity 0 is invalid. A line lacking LF is rejected. Valid item prices are all nonzero; therefore the bound division cannot divide by zero. An accepted quantity must be at most floor((2147483647 − total)/price). This ensures the product and cumulative total fit the signed positive 32-bit range. Rejected input never changes the total.

## Observed verification

- Python 3.12: 24 test methods passed; one real-MARS integration method skipped.
- 23 named cases × 2 branch modes, plus 200 seeded randomized cases × 2 modes = 446 source-model executions.
- Verified expected totals, successful adds, invalid-item and invalid-quantity counts, rejected overflow, boundary totals, repeated orders, empty order, and malformed/oversized input.
- Model checks label references, supported instructions/directives, explicit delay-slot NOPs, 32-bit arithmetic, and memory bounds/alignment for the subset used.
- Model limitations: it interprets source-level operations and models MARS console calls; it does not encode actual MIPS machine instructions or implement all simulator semantics. Official MARS JAR was unavailable; the optional integration test remains pending. UTF-8/non-ASCII behavior and EOF are not claimed as equivalent across simulators. No blanket guarantee of correctness is made.

## Learning checklist

1. Explain `$s0` (running total), `$s1` (price), `$v0/$v1` (parser return values), and `$ra` (return address).
2. Trace a valid item and an invalid quantity through the branches.
3. Explain why the bound check must happen before the multiplication.
4. Run an actual MARS transcript and compare it with the expected output.
5. Reimplement a small portion independently before describing it as personal implementation experience.
