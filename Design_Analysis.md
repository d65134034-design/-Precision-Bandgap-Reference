# Precision Analog Reference & Amplifier Design

## NGspice Simulation Portfolio

**Designer:** Dylan Heinkel  
**Tool:** NGspice (open-source SPICE simulator)  
**Date:** December 2025

---

## 1. Project Overview

This portfolio demonstrates open-source SPICE simulation work using NGspice, focused on precision analog circuit design. It includes:

1. **Brokaw Bandgap Voltage Reference** — 1.250 V output with temperature compensation
2. **3-Op-Amp Instrumentation Amplifier** — Programmable gain 1×/10×/100×/1000× with auto-zero
3. **Monte Carlo Yield Analysis** — Statistical validation across component tolerances

NGspice was chosen over commercial alternatives (LTspice, PSpice) for:
- Full scripting via `.control` blocks
- Open-source license suitable for academic publication
- Cross-platform availability (Linux, macOS, Windows)
- Python-accessible raw file output for advanced post-processing
- No vendor-specific component models that lock to one ecosystem

---

## 2. Bandgap Reference Design (`bandgap_reference.cir`)

### 2.1 Topology Selection: Brokaw Cell

The Brokaw bandgap cell is selected for its:

- **Simplicity:** Just 2 BJTs + 1 op-amp + 3 resistors for core circuit
- **Wide adoption:** Industry-standard topology in commercial parts
- **Self-biasing:** No external reference needed
- **Tunable output voltage:** Output above bandgap (1.205 V) via voltage divider

```
              Vdd
               |
            ___|___
            R_C1 R_C2
            ___| |___
               |   |
              N1   N2
            __|     |__
           |           |
          Q1          Q2(x8)
       (1 area)    (8 area)
           |           |
          GND         EM2
                       |
                      R1
                       |
                      GND

Error amp drives BG_NODE to force V(N1) = V(N2)
```

### 2.2 Temperature Compensation Theory

The bandgap cell exploits two opposing temperature dependencies:

**CTAT (Complementary To Absolute Temperature):**
- VBE has slope of approximately -2 mV/K
- Decreases as temperature increases

**PTAT (Proportional To Absolute Temperature):**
- ΔVBE between Q1 and Q2 (different current densities) has slope +0.087 mV/K
- This is multiplied by current and resistor R1 to scale

**Bandgap Sum:**
```
V_BG = VBE(Q1) + N × (kT/q) × ln(A2/A1)

Where:
- N is the gain factor (8× emitter ratio chosen)
- kT/q = thermal voltage (26 mV at 300K)
- A2/A1 = emitter area ratio = 8
- ln(8) = 2.079

At T = 300K:
V_BG = 0.65V + 53.8mV × (R_PTAT/R1) × correction factor
     ≈ 1.205V (the silicon bandgap voltage extrapolated to 0K)
```

### 2.3 Implementation Details

**Resistor R1 = 5.6 kΩ:**
- Sets PTAT current at approximately 9.6 µA per branch
- Chosen for balance between power (lower current = lower power) 
  and noise (higher current = lower noise contribution)

**Emitter ratio 8:1 (Q2 has 8× area of Q1):**
- Practical to implement (8 transistors in parallel for Q2)
- Provides good ΔVBE signal (53.8 mV at room temp)
- Higher ratios diminishing returns

**Output set to 1.250 V (not raw 1.205 V):**
- Voltage divider in feedback scales output
- Common reference value for many ADC inputs
- Headroom for output buffer operation

### 2.4 Curvature Correction (Future Enhancement)

For sub-10 ppm/°C performance, a quadratic PTAT² term is added:

```
V_BG = VBE + α × T + β × T²
                       ^
                       └── curvature correction
```

This requires additional transistors and is typically only seen in 
high-end commercial references (LM399, MAX6126, ADR45xx). Out of
scope for this baseline design.

---

## 3. Instrumentation Amplifier (`instrumentation_amp.cir`)

### 3.1 Why 3-Op-Amp Topology?

The classic 3-op-amp instrumentation amplifier provides:

- **High input impedance:** Both inputs see op-amp inputs directly (no resistor loading)
- **High CMRR:** Common-mode rejection set by matched resistors in difference amplifier
- **Programmable gain:** Single resistor (R_GAIN) controls overall gain
- **Differential input:** True differential measurement (no GND reference required)

```
       INPUT BUFFERS         DIFFERENCE AMP
       
   V+──┤A1\                  ┌── R3 ──┬── R4 ──┐
       │   \────A1_OUT───────┤        │        │
       │ +/             R_F1 │  ┌─────┤A3\    OUT
       │ R_GAIN          ────┘  │     │   \────
       │  │                     │     │ +/
       │  ├──────────────       │     │
       │ R_F2                   │     │
       │   \────A2_OUT─────┐    │  ┌──┤
   V-──┤A2/                └────┴── R5 ── R6 ── REF (=GND)
```

### 3.2 Gain Equation

```
Gain = (1 + 2*R_F/R_GAIN) × (R4/R3)

With R3=R4=R5=R6=10kΩ and R_F1=R_F2=25kΩ:
  R_GAIN = 50.5Ω    → Gain = 1001 (nominal 1000×)
  R_GAIN = 505Ω     → Gain = 100
  R_GAIN = 5.55kΩ   → Gain = 10
  R_GAIN = open     → Gain = 1
```

### 3.3 CMRR Critical: Resistor Matching

The CMRR depends critically on matched ratios:
```
CMRR ≈ Gain × R3/(R3-R4 mismatch) 

For 0.1% mismatch:  CMRR = 1000 / 0.001 = 60 dB minimum
For 0.01% mismatch: CMRR = 1000 / 0.0001 = 80 dB minimum
```

**Real-world solution:** Use matched resistor networks (laser-trimmed). 
Vishay PRA200P or LT5400 quad matched are common choices.

### 3.4 Auto-Zero Chopper Technique

Op-amp offset voltage (Vos) directly translates to input-referred error:

```
Vos_apparent = Vos / Gain  ⚠ NOT TRUE - actually multiplied by gain!
Vos_output = Vos × Gain

For Vos = 100 µV and Gain = 1000:
Output offset = 100 mV (catastrophic for low-level signals)
```

**Auto-zero technique:**
1. Modulate input at 10 kHz (chopping frequency)
2. AC-couple output (removes DC component including offset)
3. Demodulate (could be done digitally in modern designs)

Result: Effective Vos < 5 µV, much better than basic op-amp.

### 3.5 Applications

This amplifier is targeted for:
- **Wheatstone bridge sensors** (strain gauges, RTDs, load cells)
- **Thermocouple amplification** (low-level, high-impedance source)
- **Biomedical signals** (ECG, EEG with 60 Hz CM rejection)
- **Differential ADC drivers** (instrumentation-grade conversion)

---

## 4. Monte Carlo Yield Analysis (`monte_carlo.cir`)

### 4.1 Why Monte Carlo?

In production:
- Components have tolerances (1%, 0.1%, 5%)
- Manufacturing variations
- Temperature variations
- Aging effects

A nominal design may meet spec, but does it meet spec across 10,000 production units?

Monte Carlo answers this by simulating many random parameter combinations.

### 4.2 Implementation in NGspice

NGspice doesn't have built-in Monte Carlo like SPICE OPUS or LTspice's `.step param`, but the `.control` block scripting language supports:

- Random number generation (`rand`, `gauss`)
- Iterative simulations with parameter changes
- Result collection into vectors
- Statistical analysis

The included `monte_carlo.cir` demonstrates this approach.

### 4.3 Statistical Considerations

**Gaussian (Normal) Distribution:**
```
Standard tolerance representation: ±1% = ±3σ
So 1% tolerance → σ = 0.33%
Component value × (1 + 0.0033 × gauss())
```

**Tolerance Stack-Up:**
Multiple components contribute uncorrelated errors:
```
σ_total = √(σ_R1² + σ_R2² + σ_R3²)
```

For tight specs, use:
- 0.1% resistors instead of 1%
- Matched networks for ratio-sensitive parts
- Trimming or calibration to correct systematic errors

### 4.4 Expected Yield Results

For the bandgap with 1% resistors:

| Tolerance | Expected ±5mV Yield |
|-----------|---------------------|
| 5% resistors | ~30% (poor) |
| 1% resistors | ~85% (acceptable) |
| 0.1% resistors | ~99% (production grade) |
| 0.01% matched | ~99.9% (precision grade) |

---

## 5. NGspice-Specific Techniques

### 5.1 The `.control` Block

NGspice's killer feature for production work:

```spice
.control
  * Run multiple analyses
  op
  print v(out)
  
  * Sweep parameter
  let trial = 0
  while trial < 100
    alter R1 = 5600 * (1 + 0.01 * gauss)
    op
    write results.raw v(out)
    let trial = trial + 1
  end
.endc
```

This avoids the typical SPICE limitation of needing external scripts.

### 5.2 Behavioral Modeling

NGspice supports behavioral sources (B-elements) for clean macromodeling:

```spice
* Behavioral voltage source with arbitrary expression
B_OUT OUT 0 V = LIMIT(V(IN_P) - V(IN_N), -5, 5) * 1000

* Useful for fast op-amp models without convergence issues
```

### 5.3 Multi-Analysis Scripts

Single file runs multiple analyses sequentially:

```
.control
  * DC operating point
  op
  
  * AC analysis
  ac dec 10 1 1Meg
  meas ac bw FIND vdb(out) WHEN vdb(out)=-3
  
  * Transient
  tran 1u 10m
  
  * Noise
  noise v(out) V1 dec 10 1 10k
.endc
```

### 5.4 Raw File Format

NGspice writes analysis results to .raw files in either:
- ASCII format (human-readable, parseable by Python)
- Binary format (compact, faster)

The `analyze_results.py` script demonstrates ASCII parsing.

---

## 6. Validation Methodology

### 6.1 Hand Calculations First

Before any simulation, verify by hand:
- DC operating points (Kirchhoff's laws)
- Approximate gain/bandwidth
- Power dissipation estimates

Mismatch between hand calc and sim = bug in one or the other.

### 6.2 Sensitivity Analysis

Test each design parameter:
- Component tolerances (1%, 0.1%)
- Temperature extremes (-40°C, +125°C)
- Supply voltage range (3.0V to 6.0V)

If any sensitivity is excessive, redesign or add compensation.

### 6.3 Worst-Case Corner Simulation

Combine all worst-case conditions:
- Max temperature + max supply + max component tolerance
- Min temperature + min supply + min component tolerance
- All process corners (slow, fast, typical)

A design that passes all corners has production margin.

### 6.4 Real Silicon Validation Required

Simulation has limits:
- **Model accuracy:** SPICE models are approximations
- **Parasitic effects:** Layout adds capacitance/inductance not in schematic
- **Process variations:** Real silicon has correlations not captured

Always validate prototype hardware before committing to production.

---

## 7. References

### NGspice Documentation
- NGspice User's Manual (current version 42)
- NGspice Tutorial (excellent examples for beginners)
- Linear and Non-Linear Analysis Methods chapter

### Bandgap Theory
- **Brokaw, A.P.** (1974). "A Simple Three-Terminal IC Bandgap Reference." IEEE JSSC
- **Razavi, B.** (2017). *Design of Analog CMOS Integrated Circuits*, 2nd Ed.
- **Gray, P., Hurst, P., Lewis, S., Meyer, R.** (2009). *Analysis and Design of Analog Integrated Circuits*

### Instrumentation Amplifier
- **Kitchin & Counts** (Analog Devices). "A Designer's Guide to Instrumentation Amplifiers"
- **AD620 Application Notes** (industry-standard reference)
- **Williams, J.** (Linear Technology). "Application Note 43: Bridge Circuits"

### Monte Carlo Methods
- **Press et al.** (2007). *Numerical Recipes*, 3rd Ed.
- **Sigma Yield Analysis** — Vector Tools / SPICE community

---

**Dylan Heinkel**  
*Analog & Mixed-Signal Design*
