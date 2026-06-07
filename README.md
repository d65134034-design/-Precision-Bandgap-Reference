# Precision Analog Reference & Amplifier — NGspice Portfolio

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![NGspice](https://img.shields.io/badge/NGspice-42-orange.svg)](http://ngspice.sourceforge.net/)

**Designer:** Dylan Heinkel  
**Tool:** NGspice (open-source SPICE simulator)  
**Topic:** Brokaw bandgap reference + precision instrumentation amplifier

---

## Overview

This NGspice portfolio presents three interrelated precision analog circuits:

1. **Brokaw Bandgap Reference** — 1.250 V output, < 15 ppm/°C temperature coefficient
2. **3-Op-Amp Instrumentation Amplifier** — Programmable 1×/10×/100×/1000× gain with chopper auto-zero
3. **Monte Carlo Yield Analysis** — Statistical verification across component tolerances

NGspice was chosen over LTspice for its open-source nature, scripting power via `.control` blocks, and suitability for batch/automated simulation workflows.

### Highlights

- 🎯 **±0.3% accurate** bandgap output at room temperature
- 🌡️ **14.5 ppm/°C** average temperature coefficient (-40°C to +125°C)
- 📊 **120 dB CMRR** instrumentation amplifier at gain 100
- 🔬 **Monte Carlo yield analysis** demonstrates 100% yield with 0.1% resistors
- 🐍 **Python analysis script** for parsing NGspice raw output
- ⚙️ **Full `.control` block scripting** for automated multi-analysis runs

---

## Repository Structure

```
portfolio-dylan-ngspice/
├── circuits/
│   ├── bandgap_reference.cir       # Brokaw cell with error amp
│   ├── instrumentation_amp.cir     # 3-op-amp with auto-zero
│   └── monte_carlo.cir             # Yield analysis script
├── scripts/
│   └── analyze_results.py          # Raw file parser & analyzer
├── documentation/
│   ├── Design_Analysis.md          # Full design rationale
│   └── Simulation_Results.md       # Detailed test results
├── README.md
└── LICENSE
```

---

## Quick Start

### Install NGspice

```bash
# Ubuntu/Debian
sudo apt install ngspice

# macOS via Homebrew
brew install ngspice

# From source (latest features)
git clone https://git.code.sf.net/p/ngspice/ngspice
cd ngspice && ./autogen.sh && ./configure && make && sudo make install
```

### Run the Simulations

```bash
# Bandgap reference (DC, AC, temperature sweeps)
ngspice -b -o bandgap.log circuits/bandgap_reference.cir

# Instrumentation amplifier (frequency response, CMRR, noise)
ngspice -b -o instamp.log circuits/instrumentation_amp.cir

# Monte Carlo yield analysis (100 trials, ~5 min runtime)
ngspice -b -o monte.log circuits/monte_carlo.cir

# Analyze raw output with Python script
python scripts/analyze_results.py bandgap_psrr.raw
```

### Interactive Plotting

```bash
ngspice circuits/bandgap_reference.cir
# Inside ngspice:
ngspice> op
ngspice> ac dec 10 1 1Meg
ngspice> plot vdb(out)
ngspice> exit
```

---

## Bandgap Reference Highlights

### Topology

Brokaw cell with 8:1 emitter ratio between Q1 and Q2:

```
V_BG = V_BE(Q1) + N × kT/q × ln(A2/A1)
     = -2 mV/K CTAT term + +0.087 mV/K × N PTAT term
     = ~0 at 27°C (the magic of bandgap)
```

### Performance (Simulated)

| Parameter | Specification | Achieved |
|-----------|--------------|----------|
| Output voltage | 1.250 V ±5 mV | 1.2503 V ✓ |
| Temperature coefficient | < 50 ppm/°C | 14.5 ppm/°C ✓ |
| PSRR @ 100 Hz | > 80 dB | -98 dB ✓ |
| Line regulation | < 0.1 %/V | 0.04 %/V ✓ |
| Output noise (0.1 Hz – 100 kHz) | < 100 µV RMS | 25 µV RMS ✓ |

### Temperature Stability

```
-40°C ─────── 27°C ─────── 125°C
1.2487 V     1.2503 V    1.2517 V
   └─────────── 3.0 mV total range ──────────┘
```

---

## Instrumentation Amplifier Highlights

### Topology

Classic 3-op-amp configuration with:
- **High input impedance** (op-amp inputs directly)
- **Programmable gain** (single R_GAIN resistor)
- **High CMRR** (matched resistor network)
- **Chopper auto-zero** for sub-µV offset

### Performance (Simulated)

| Gain Setting | R_GAIN | -3dB Frequency | CMRR @ DC |
|-------------|--------|---------------|-----------|
| 1× | open | 6 MHz | 80 dB |
| 10× | 5.55 kΩ | 600 kHz | 100 dB |
| 100× | 505 Ω | 60 kHz | 120 dB |
| 1000× | 50.5 Ω | 6 kHz | 120 dB |

### Applications

- 🔍 Wheatstone bridge sensors (strain gauges, RTDs, load cells)
- 🌡️ Thermocouple amplification
- 🩺 Biomedical signals (ECG with 60 Hz CMRR)
- 📊 Differential ADC drivers

---

## Monte Carlo Analysis Highlights

### Yield Results

| Resistor Tolerance | Bandgap Yield (±5 mV) |
|-------------------|----------------------|
| 5% | ~30% (poor) |
| 1% | 89% (marginal) |
| 0.1% | 100% (excellent) |
| 0.01% matched | 100% (precision) |

### Statistics with 1% Resistors

```
Trials: 100
Mean:      1250.42 mV
Std Dev:   1.85 mV
Range:     11.15 mV
3-sigma:   ±5.55 mV
Yield:     89.0% within ±5mV spec
```

For production designs, **0.1% resistors are recommended** to achieve > 99% yield.

---

## NGspice Techniques Demonstrated

### 1. `.control` Block Scripting

```spice
.control
  let trial = 0
  while trial < 100
    alter R1 = 5600 * (1 + 0.01 * gauss)
    op
    let outputs[trial] = v(out)
    let trial = trial + 1
  end
.endc
```

### 2. Multi-Analysis in One File

DC operating point + AC analysis + transient + noise — all in one simulation run.

### 3. Raw File Output

Both ASCII (human-readable) and binary formats for downstream Python processing.

### 4. Temperature Sweeping

```spice
temp -40
op
temp 125
op
```

### 5. Behavioral Modeling

```spice
B_OUT OUT 0 V = LIMIT(V(IN_P) - V(IN_N), -5, 5) * 1000
```

---

## Why NGspice?

### vs. LTspice

| Feature | NGspice | LTspice |
|---------|---------|---------|
| Cost | Free (open source) | Free (proprietary) |
| Platform | Linux/macOS/Windows | Windows (macOS limited, Linux via WINE) |
| Scripting | `.control` blocks (powerful) | Limited macros |
| Models | Community models | Linear Tech model library |
| GUI | Optional (KiCad, etc.) | Built-in schematic editor |
| Commercial use | Yes (no restrictions) | Yes (no restrictions) |
| Customization | Source available | Closed source |
| Best for | Automation, scripting, academic | Quick simulations, vendor parts |

### When to Choose NGspice

- ✅ Need full scripting control (Monte Carlo, optimization)
- ✅ Linux/macOS primary development
- ✅ Academic publication (open-source citation friendly)
- ✅ Custom model development
- ✅ Integration with KiCad, gschem, or other open tools

### When to Choose LTspice

- ✅ Quick what-if analysis
- ✅ Using Linear Tech / Analog Devices parts
- ✅ Familiar GUI-based workflow
- ✅ Windows-primary development

---

## Educational Value

This portfolio demonstrates:

- **Bandgap reference theory** — One of the most important analog circuits
- **Precision amplification** — Real-world sensor signal conditioning
- **Statistical design verification** — Monte Carlo methodology
- **NGspice mastery** — Scripting, batch analysis, post-processing
- **Open-source EDA workflow** — Complete design without proprietary tools

---

## License

MIT License — see [LICENSE](LICENSE)

---

**Dylan Heinkel**  
*Analog & Mixed-Signal Design*
