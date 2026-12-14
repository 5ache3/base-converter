#  Base Converter (ManimGL)

A **visual base conversion tool** built with [ManimGL](https://github.com/3b1b/manim) to **demonstrate how integers are converted between different number bases** through engaging **animated visualizations**.

---

##  Features

-  Convert integers between **any bases (2–16)**  
-  **Step-by-step visual breakdown** of the division/remainder conversion method  
-  A second **base 10 → base 2** method: subtract the largest power of 2 that fits until 0 is left  
-  Supports **power-of-two bases** (2, 4, 8, 16)  
-  Includes **binary logic operations**: `AND`, `OR`, `XOR`  
-  Uses **ManimGL animations** for clear and intuitive demonstrations  

---

##  Requirements

- **Python 3.8+**
- **[ManimGL](https://github.com/3b1b/manim)**
- **LaTeX compiler:** [MikTeX](https://miktex.org/download)
- *(Optional)* [virtualenv](https://pypi.org/project/virtualenv/)

### Installation

```bash
pip install manimgl
```

## ⚙️ Setup

1. Clone the repository:

```bash
git clone https://github.com/5ache3/base-converter.git
cd base-convertor
```


##  Usage

The project now features a CLI for easy interaction. You can perform base conversions and logic operations directly from your terminal.

### Base Conversion
Convert numbers between any bases from 2 to 16.

**Syntax:**
```bash
python main.py convert <number> <source_base> <target_base> [options]
```

**Common Options:**
- `--no-animate`: Skip the animation and produce an image instead.
- `--no-table`: Hide the conversion/truth table.
- `--precision N`: For fractional numbers, the maximum number of fractional digits to compute (1–32, default 8).

**Example:**
```bash
python main.py convert 1251 10 2
```

### Base 10 → Base 2 with Powers of 2
`--method powers` shows a second way to convert a base 10 integer to binary. Instead of dividing by 2 repeatedly, it:
1. lists the powers of 2 up to the number (2ⁿ ≤ number < 2ⁿ⁺¹),
2. subtracts the largest power of 2 that fits, keeps its exponent, and repeats on what is left until it reaches 0,
3. writes the number as a sum of powers of 2, e.g. 48 = 2⁵ + 2⁴ = 32 + 16,
4. writes a 1 under every power that was used and a 0 under the others: (48)₁₀ = (110000)₂.

It works on integers from 0 to 65535 (16 bits), so the table of powers stays readable.

```bash
python main.py convert 48 10 2 --method powers
python main.py convert 1251 10 2 --method powers --no-animate
```

### Fractional Numbers
Numbers can have a fractional part, e.g. `12.375` or `C.6`:
- **Base 10 → N:** the integer part uses repeated division and the fractional part uses repeated multiplication. When a fraction comes back, the repeating digits are marked with an overline, e.g. (0.1)₁₀ = 0.0 followed by `0011` repeating forever. If no cycle is found within `--precision` digits, the result is cut off and shown with `≈`.
- **Base N → 10:** the expansion uses negative powers of the base, e.g. 3⁻¹ = 1/3.
- **Between 2, 4, 8 and 16:** the bits are regrouped around the point, leftwards for the integer part and rightwards for the fraction. Padding zeros are shown in grey.

```bash
python main.py convert 0.1 10 2 --no-animate
python main.py convert 7.4 8 16 --no-animate
python main.py convert 3.14 10 16 --precision 12
```

### Negative Integers (Signed Binary)
Negative integers are written in binary with one of the two standard representations, on a fixed number of bits:
- `--signed sm`: **sign-magnitude** (signe et valeur absolue). The first bit is the sign and the remaining bits hold |x|. Range on n bits: −(2ⁿ⁻¹−1) … 2ⁿ⁻¹−1.
- `--signed c2`: **two's complement** (complément à 2). Write |x| on n bits, invert every bit, then add 1. Range on n bits: −2ⁿ⁻¹ … 2ⁿ⁻¹−1.

`--bits N` sets the width (2–32, default 8). Conversions go both ways between base 10 and base 2. From base 2, the width is the length of the pattern, and the decoding uses bit weights (in two's complement the top bit weighs −2ⁿ⁻¹).

```bash
python main.py convert -6 10 2 --signed c2               # -6 -> 11111010
python main.py convert -6 10 2 --signed sm               # -6 -> 10000110
python main.py convert -100 10 2 --signed c2 --bits 16
python main.py convert 11111010 2 10 --signed c2         # -> -6
```

A negative number without `--signed` is rejected with a message asking you to choose a representation.

### Logic Operations
Perform bitwise logic operations (`AND`, `OR`, `XOR`) on two numbers.

**Syntax:**
```bash
python main.py logic <a> <b> <base> <operation> [options]
```

**Example:**
```bash
python main.py logic 76F2 543F 16 OR --no-animate
```

### Binary Arithmetic
Add or multiply two non-negative integers in binary, column by column, the way it is done on paper. The numbers can be written in any base (2–16): they are converted to binary first, and the result is converted back.
- `ADD`: addition with the carries (retenues) written above each column.
- `MUL`: long multiplication. There is one partial product per multiplier bit: the multiplicand shifted for a 1, a row of zeros for a 0. The partial products are then added with their carries, which can be more than 1 when several rows are added.

A side box lists the bit rules (hide it with `--no-table`). Operands are limited to 32 bits for `ADD` and 16 bits for `MUL`.

**Syntax:**
```bash
python main.py arith <a> <b> <base> {ADD,MUL} [options]
```

**Examples:**
```bash
python main.py arith 1011 110 2 ADD
python main.py arith 13 11 10 MUL --no-animate
```

---

## ⚡ Caching System

To avoid redundant rendering, the project includes an automatic caching system.
- Computed scenes (videos or images) are tracked in `scene_cache.json`.
- If you run a command with parameters that have already been computed, the CLI will skip rendering and return the path to the existing file.
- If an output file is deleted, the cache will automatically re-render it on the next run.

---

##  Examples

### Base Conversion (Decimal to Binary)
```bash
python main.py convert 1251 10 2
```
![1251-B10_to_B2](assets/1251-B10_to_B2.png)

### Decimal to Binary with Powers of 2
```bash
python main.py convert 1251 10 2 --method powers --no-animate
```
![1251-B10_to_B2-powers](assets/1251-B10_to_B2-powers.png)

### Hexadecimal Conversion
```bash
python main.py convert 3F1B 16 10 --no-animate
```
![3F1B-B16_to_B10](assets/3F1B-B16_to_B10.png)

### Fractional Number (Decimal to Binary, Repeating)
```bash
python main.py convert 0.1 10 2 --no-animate
```
![0p1-B10_to_B2-8d](assets/0p1-B10_to_B2-8d.png)

### Fractional Number (Octal to Hexadecimal)
```bash
python main.py convert 7.4 8 16 --no-animate
```
![7p4-B8_to_B16](assets/7p4-B8_to_B16.png)

### Two's Complement (−6 on 8 bits)
```bash
python main.py convert -6 10 2 --signed c2 --no-animate
```
![m6-B10_to_B2-c2-8bits](assets/m6-B10_to_B2-c2-8bits.png)

### Reading a Two's Complement Pattern
```bash
python main.py convert 11111010 2 10 --signed c2 --no-animate
```
![11111010-B2_to_B10-c2](assets/11111010-B2_to_B10-c2.png)

### Binary Addition (11 + 6)
```bash
python main.py arith 11 6 10 ADD --no-animate
```
![ADD11-6-B10](assets/ADD11-6-B10.png)

### Binary Multiplication (13 × 11)
```bash
python main.py arith 13 11 10 MUL --no-animate
```
![MUL13-11-B10](assets/MUL13-11-B10.png)

### Logic Operation (OR in Hex)
```bash
python main.py logic 76F2 543F 16 OR --no-animate
```
![OR76F2-543F-B16](assets/OR76F2-543F-B16.png)

---

##  Inspiration
Created to help students and educators visualize base conversion algorithms and binary logic in an intuitive and interactive way.

**Made with love for math, logic, and visualization 🙃.**
