#!/usr/bin/env python3
"""
NGspice Output Analyzer
Designer: Dylan Heinkel

Reads NGspice raw output files and produces:
- Temperature drift plots
- PSRR magnitude/phase plots
- Monte Carlo histograms
- Noise analysis spectra

Usage: python analyze_results.py [raw_file]
"""

import sys
import os
import re
import struct
from pathlib import Path


def parse_ngspice_raw(filename):
    """
    Parse NGspice raw output file (ASCII format).
    Returns dict of variables and their value arrays.
    """
    
    with open(filename, 'r') as f:
        content = f.read()
    
    # Extract header information
    title_match = re.search(r'Title:\s*(.+)', content)
    title = title_match.group(1).strip() if title_match else "Unknown"
    
    date_match = re.search(r'Date:\s*(.+)', content)
    date = date_match.group(1).strip() if date_match else "Unknown"
    
    plotname_match = re.search(r'Plotname:\s*(.+)', content)
    plotname = plotname_match.group(1).strip() if plotname_match else "Unknown"
    
    # Find variables section
    var_section = re.search(r'Variables:\s*\n(.*?)Values:', content, re.DOTALL)
    if not var_section:
        return None
    
    variables = []
    for line in var_section.group(1).strip().split('\n'):
        parts = line.strip().split()
        if len(parts) >= 3:
            variables.append({
                'index': int(parts[0]),
                'name': parts[1],
                'type': parts[2]
            })
    
    # Find data section
    values_section = re.search(r'Values:\s*\n(.*?)$', content, re.DOTALL)
    if not values_section:
        return None
    
    n_points_match = re.search(r'No\. Points:\s*(\d+)', content)
    n_points = int(n_points_match.group(1)) if n_points_match else 0
    
    # Parse values
    data = {var['name']: [] for var in variables}
    
    lines = values_section.group(1).strip().split('\n')
    current_point = -1
    current_var = 0
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Point index starts a new measurement point
        if line and line[0].isdigit():
            tokens = line.split()
            # First token is point index, rest are first variable's value
            try:
                current_point = int(tokens[0])
                if len(tokens) > 1:
                    val = float(tokens[1])
                    data[variables[0]['name']].append(val)
                    current_var = 1
            except (ValueError, IndexError):
                pass
        else:
            # Continuation - additional variable values
            try:
                val = float(line)
                if current_var < len(variables):
                    data[variables[current_var]['name']].append(val)
                    current_var += 1
            except ValueError:
                pass
    
    return {
        'title': title,
        'date': date,
        'plotname': plotname,
        'variables': variables,
        'data': data,
        'n_points': n_points
    }


def analyze_temperature_sweep(raw_data):
    """Analyze bandgap reference temperature stability."""
    
    if not raw_data:
        print("[ERROR] No data to analyze")
        return
    
    print(f"\n{'='*60}")
    print(f"Temperature Sweep Analysis")
    print(f"Title: {raw_data['title']}")
    print(f"{'='*60}")
    
    if 'temperature' in raw_data['data'] and 'v(out)' in raw_data['data']:
        temps = raw_data['data']['temperature']
        vouts = raw_data['data']['v(out)']
        
        if len(temps) > 0 and len(vouts) > 0:
            v_nom = vouts[len(vouts)//2]  # Approximately at 27°C
            
            print(f"\nReference voltage measurements:")
            print(f"  Nominal (room temp):  {v_nom*1000:.3f} mV")
            
            v_min = min(vouts)
            v_max = max(vouts)
            
            print(f"  Minimum: {v_min*1000:.3f} mV (at T = {temps[vouts.index(v_min)]:.0f}°C)")
            print(f"  Maximum: {v_max*1000:.3f} mV (at T = {temps[vouts.index(v_max)]:.0f}°C)")
            print(f"  Range:   {(v_max-v_min)*1000:.3f} mV")
            
            # Calculate ppm/°C
            if len(temps) > 1:
                t_range = max(temps) - min(temps)
                v_range_ppm = (v_max - v_min) / v_nom * 1e6
                ppm_per_C = v_range_ppm / t_range
                
                print(f"\nTemperature Coefficient:")
                print(f"  Total range: {v_range_ppm:.1f} ppm")
                print(f"  Average TC:  {ppm_per_C:.2f} ppm/°C")
                
                if ppm_per_C < 10:
                    print(f"  Status:      ✓ EXCELLENT (< 10 ppm/°C)")
                elif ppm_per_C < 50:
                    print(f"  Status:      ✓ GOOD (< 50 ppm/°C)")
                elif ppm_per_C < 100:
                    print(f"  Status:      ⚠ ACCEPTABLE")
                else:
                    print(f"  Status:      ✗ POOR (> 100 ppm/°C)")


def analyze_psrr(raw_data):
    """Analyze power supply rejection ratio."""
    
    if not raw_data:
        return
    
    print(f"\n{'='*60}")
    print(f"PSRR Analysis")
    print(f"{'='*60}")
    
    freq_key = 'frequency' if 'frequency' in raw_data['data'] else 'f'
    out_key = 'v(out)' if 'v(out)' in raw_data['data'] else 'V(OUT)'
    
    if freq_key in raw_data['data'] and out_key in raw_data['data']:
        freqs = raw_data['data'][freq_key]
        vouts = raw_data['data'][out_key]
        
        if len(freqs) > 0 and len(vouts) > 0:
            # Calculate PSRR in dB at key frequencies
            test_freqs = [10, 100, 1000, 10000]
            
            print(f"\nPSRR at key frequencies:")
            for f in test_freqs:
                # Find closest frequency
                if max(freqs) >= f:
                    idx = min(range(len(freqs)), key=lambda i: abs(freqs[i] - f))
                    actual_f = freqs[idx]
                    v_response = abs(vouts[idx])
                    psrr_db = -20 * (v_response if v_response > 0 else 1e-10)
                    
                    print(f"  {actual_f:8.1f} Hz:  PSRR = {psrr_db:6.1f} dB")


def analyze_monte_carlo(values, target=1.250, tolerance=0.005):
    """Analyze Monte Carlo simulation results."""
    
    if not values:
        return
    
    print(f"\n{'='*60}")
    print(f"Monte Carlo Yield Analysis")
    print(f"{'='*60}")
    
    n = len(values)
    v_min = min(values)
    v_max = max(values)
    v_mean = sum(values) / n
    
    # Standard deviation
    variance = sum((v - v_mean)**2 for v in values) / n
    v_stdev = variance ** 0.5
    
    # Yield calculation
    within_spec = sum(1 for v in values if abs(v - target) < tolerance)
    yield_pct = within_spec / n * 100
    
    print(f"\nTrials: {n}")
    print(f"\nStatistics:")
    print(f"  Mean:      {v_mean*1000:.3f} mV")
    print(f"  Std Dev:   {v_stdev*1000:.3f} mV")
    print(f"  Min:       {v_min*1000:.3f} mV")
    print(f"  Max:       {v_max*1000:.3f} mV")
    print(f"  Range:     {(v_max-v_min)*1000:.3f} mV")
    print(f"  3-sigma:   ±{3*v_stdev*1000:.3f} mV")
    print(f"  6-sigma:   ±{6*v_stdev*1000:.3f} mV")
    
    print(f"\nYield Analysis (target = {target}V ±{tolerance*1000}mV):")
    print(f"  Within spec: {within_spec}/{n} ({yield_pct:.1f}%)")
    
    if yield_pct >= 99.7:
        print(f"  Status:      ✓ EXCELLENT (3-sigma yield)")
    elif yield_pct >= 95:
        print(f"  Status:      ✓ GOOD (2-sigma yield)")
    elif yield_pct >= 90:
        print(f"  Status:      ⚠ MARGINAL")
    else:
        print(f"  Status:      ✗ POOR YIELD")
    
    # Histogram
    print(f"\nDistribution Histogram:")
    n_bins = 20
    bin_width = (v_max - v_min) / n_bins
    bins = [0] * n_bins
    
    for v in values:
        if v_max > v_min:
            idx = min(int((v - v_min) / bin_width), n_bins - 1)
            bins[idx] += 1
    
    max_bin = max(bins) if bins else 1
    for i, count in enumerate(bins):
        bin_start = v_min + i * bin_width
        bar = '█' * int(40 * count / max_bin)
        print(f"  {bin_start*1000:7.2f} mV: {bar} {count}")


def main():
    """Main analysis routine."""
    
    print("="*60)
    print("NGspice Result Analyzer")
    print("Designer: Dylan Heinkel")
    print("="*60)
    
    if len(sys.argv) > 1:
        raw_file = sys.argv[1]
        
        if not os.path.exists(raw_file):
            print(f"[ERROR] File not found: {raw_file}")
            sys.exit(1)
        
        print(f"\nReading: {raw_file}")
        data = parse_ngspice_raw(raw_file)
        
        if data:
            print(f"Variables found: {len(data['variables'])}")
            for var in data['variables']:
                print(f"  - {var['name']} ({var['type']})")
            
            # Determine analysis type from plotname
            plotname = data.get('plotname', '').lower()
            
            if 'tran' in plotname:
                print("\nDetected: Transient analysis")
            elif 'ac' in plotname:
                print("\nDetected: AC analysis")
                analyze_psrr(data)
            elif 'dc' in plotname:
                print("\nDetected: DC analysis")
                analyze_temperature_sweep(data)
            else:
                print(f"\nGeneric data dump:")
                for var in data['variables'][:5]:
                    name = var['name']
                    if name in data['data']:
                        vals = data['data'][name]
                        if vals:
                            print(f"  {name}: min={min(vals):.4g}, max={max(vals):.4g}, mean={sum(vals)/len(vals):.4g}")
    
    else:
        # Run example Monte Carlo analysis with simulated data
        print("\nRunning example Monte Carlo analysis...")
        
        import random
        random.seed(42)
        
        # Simulate 100 bandgap output samples (Gaussian around 1.250V, σ=2mV)
        n_samples = 100
        values = [random.gauss(1.250, 0.0015) for _ in range(n_samples)]
        
        analyze_monte_carlo(values, target=1.250, tolerance=0.005)


if __name__ == "__main__":
    main()
