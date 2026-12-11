#!/usr/bin/env python3
"""Pixel diff analysis for hodie frames using pure PIL/Python (no numpy)."""

from PIL import Image
import os
import sys

FRAME_DIR = "/tmp/hodie-full-frames"

def load_frame(n):
    """Load frame as list of pixel tuples (r, g, b)."""
    path = os.path.join(FRAME_DIR, f"frame_{n:04d}.png")
    im = Image.open(path)
    # Convert to RGB if needed
    if im.mode != 'RGB':
        im = im.convert('RGB')
    return list(im.getdata())

def diff_stats(pixels_a, pixels_b):
    """Compute MAD and fraction of pixels changed > 10/255."""
    total_pixels = len(pixels_a)
    sum_diff = 0.0
    changed_count = 0
    
    for pa, pb in zip(pixels_a, pixels_b):
        # Max channel difference
        max_diff = max(abs(pa[0] - pb[0]), abs(pa[1] - pb[1]), abs(pa[2] - pb[2]))
        sum_diff += max_diff
        if max_diff > 10:
            changed_count += 1
    
    mad = sum_diff / total_pixels
    frac = changed_count / total_pixels
    return mad, frac

def analyze_pair(n, n2):
    """Analyze pair (n, n+1) and also compute (n, n+2) and (n+1, n+2)."""
    print(f"\n=== Frame {n:04d} vs {n2:04d} ===")
    a = load_frame(n)
    b = load_frame(n2)
    mad, frac = diff_stats(a, b)
    print(f"  MAD: {mad:.4f}, frac>10: {frac:.6f} ({frac*100:.2f}%)")
    return mad, frac

def analyze_triplet(n):
    """Analyze n, n+1, n+2 for 1-frame spike."""
    print(f"\n{'='*60}")
    print(f"TRIPLET: {n:04d} -> {n+1:04d} -> {n+2:04d}")
    print(f"{'='*60}")
    
    a = load_frame(n)
    b = load_frame(n+1)
    c = load_frame(n+2)
    
    mad_ab, frac_ab = diff_stats(a, b)
    mad_bc, frac_bc = diff_stats(b, c)
    mad_ac, frac_ac = diff_stats(a, c)
    
    print(f"  {n:04d} -> {n+1:04d}: MAD={mad_ab:.4f}, frac>10={frac_ab:.6f} ({frac_ab*100:.2f}%)")
    print(f"  {n+1:04d} -> {n+2:04d}: MAD={mad_bc:.4f}, frac>10={frac_bc:.6f} ({frac_bc*100:.2f}%)")
    print(f"  {n:04d} -> {n+2:04d}: MAD={mad_ac:.4f}, frac>10={frac_ac:.6f} ({frac_ac*100:.2f}%)")
    
    # Spike detection: if both consecutive diffs are much larger than skip diff
    spike_ratio_ab = mad_ab / mad_ac if mad_ac > 0 else 0
    spike_ratio_bc = mad_bc / mad_ac if mad_ac > 0 else 0
    
    print(f"  Spike ratios: AB/AC={spike_ratio_ab:.2f}, BC/AC={spike_ratio_bc:.2f}")
    
    is_spike = (spike_ratio_ab > 1.5 and spike_ratio_bc > 1.5) or \
               (frac_ab > frac_ac * 2 and frac_bc > frac_ac * 2)
    
    if is_spike:
        print(f"  >>> SPIKE DETECTED at frame {n+1:04d} <<<")
    
    return {
        'n': n,
        'mad_ab': mad_ab, 'frac_ab': frac_ab,
        'mad_bc': mad_bc, 'frac_bc': frac_bc,
        'mad_ac': mad_ac, 'frac_ac': frac_ac,
        'spike': is_spike
    }

# Define all pairs to check
pairs = [
    # Shot 1: frames ~36-116
    50, 60, 70, 80, 90, 100, 110,
    # Shot 2: frames ~156-236
    170, 180, 190, 200, 210, 220, 230,
    # Shot 3: frames ~276-356
    290, 300, 310, 320, 330, 340, 350,
]

print("Loading first frame to verify...")
test = load_frame(1)
print(f"Frame dimensions: {len(test)} pixels ({int(len(test)**0.5)}x{int(len(test)**0.5)} approx)")
print(f"Total frames to analyze: {len(pairs)}")

results = []
for n in pairs:
    result = analyze_triplet(n)
    results.append(result)

# Summary
print("\n" + "="*60)
print("SUMMARY")
print("="*60)
print(f"{'Frame':>6}  {'MAD_AB':>8}  {'FRAC_AB':>8}  {'MAD_BC':>8}  {'FRAC_BC':>8}  {'MAD_AC':>8}  {'FRAC_AC':>8}  {'SPIKE':>5}")
print("-"*90)
for r in results:
    spike_str = "YES" if r['spike'] else "no"
    print(f"{r['n']:04d}    {r['mad_ab']:8.4f}  {r['frac_ab']:8.6f}  {r['mad_bc']:8.4f}  {r['frac_bc']:8.6f}  {r['mad_ac']:8.4f}  {r['frac_ac']:8.6f}  {spike_str:>5}")

# Also check boundary frames for comparison
print("\n" + "="*60)
print("BOUNDARY FRAMES (for reference)")
print("="*60)
boundary_pairs = [36, 116, 156, 236, 276, 356]
for n in boundary_pairs:
    result = analyze_triplet(n)
    results.append(result)