# Campus Cafe — MIPS Assembly Practice

An interactive cafe ordering exercise for **CECS 217: Computer Organization and Architecture**, University of Jeddah. The original team coursework covered menu display, input, branching, and validation. My documented contribution focused on those areas. This independent portfolio adaptation completes the missing order calculation and exit flow with AI-assisted code and tests; it is not a copy of the complete group submission.

## Features

- Four fixed-price products: coffee (8 SAR), tea (5 SAR), sandwich (15 SAR), and cookie (6 SAR).
- Repeated ordering and a final total in whole SAR.
- Item/quantity validation, bounded decimal input parsing, and recovery from invalid entries.
- Checked arithmetic: rejects an order item before multiplication or addition could exceed the signed 32-bit total; accepted orders are preserved.
- Explicit branch delay-slot NOPs and a leaf input subroutine.

## Run with MARS

The assembly targets the MARS MIPS32 educational syscall interface. Open `campus_cafe.asm` in an installed MARS simulator (for example, MARS 4.5), assemble, and run. Select items 1–4, enter positive quantities, and enter item 0 to finish.

Alternatively, with a locally installed MARS JAR and Java:

```sh
java -jar /path/to/Mars4_5.jar nc sm campus_cafe.asm
```

Example interaction (expected):
```text
Enter item number: 1
Enter quantity: 2
Order item added.
Enter item number: 3
Enter quantity: 1
Order item added.
Enter item number: 0

Order finished.
Total: 31 SAR
```

## Test

Python 3.10+; standard library only.

```sh
python3 -m unittest discover -s tests -v
```

Local verification: **24 passing test methods**, including 23 targeted transcripts and one test running 200 seeded randomized transcripts. Each transcript runs with delay slots enabled and disabled (446 modeled executions). The tests compare the assembly-source execution model to an independent arithmetic/validation reference. One optional real-MARS integration test is skipped unless a local JAR is supplied.

For actual simulator verification (Linux/macOS):
```sh
MARS_JAR=/path/to/Mars4_5.jar python3 -m unittest discover -s tests -v
```

PowerShell:
```powershell
$env:MARS_JAR = "C:\path\to\Mars4_5.jar"
python -m unittest discover -s tests -v
```

**Verification boundary:** the source interpreter is a small test model, not a MIPS assembler or an official simulator. MARS was unavailable in the local review environment, so assembly and execution in the actual simulator are still unverified. The optional integration runner exercises the same ASCII transcripts on MARS when available. The console contract is line-based, ASCII decimal input under MARS-style syscall 8; non-ASCII handling, EOF and other simulators are not guaranteed. Finish explicitly with item 0.

See [REVIEW.md](REVIEW.md) for the source review, changes, and test evidence.
