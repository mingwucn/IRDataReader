#!/usr/bin/env python3
"""
main.py - Convert .ravi video files to scientific temperature data.

Loads encrypted calibration, decrypts in memory, maps raw values to temperature,
and exports to H5, CSV, and normalized PNG images with a global colorbar.

Usage:
    python main.py <input.ravi> [--output-dir OUTPUT_DIR]
"""

import sys
import os
import argparse
import glob
import numpy as np
import pandas as pd
import h5py
import matplotlib
import matplotlib.pyplot as plt
from cryptography.fernet import Fernet
from tqdm import tqdm
import cv2

# ============================================================================
# CONFIGURATION
# ============================================================================

KEY = b"QBDaMhtQbD5ziwt4ExyD9Zci_zgh4zXwPMAXLhchoVo="

# Paths
CALI_BIN = "cali.bin"

# ============================================================================
# CALIBRATION LOADING
# ============================================================================

def load_calibration():
    """
    Load and decrypt cali.bin, parse CSV content into raw->temp lookup arrays.
    Returns (raw_vals, temp_vals) sorted for numpy.interp.
    """
    if not os.path.exists(CALI_BIN):
        raise FileNotFoundError(f"Calibration file {CALI_BIN} not found.")
    
    cipher = Fernet(KEY)
    with open(CALI_BIN, "rb") as f:
        encrypted = f.read()
    
    # Decrypt
    csv_bytes = cipher.decrypt(encrypted)
    # Parse CSV (assuming two columns: raw value, temperature)
    # Use pandas for simplicity, but could also parse manually
    import io
    df = pd.read_csv(io.BytesIO(csv_bytes), header=None, sep='\s+')
    # Ensure we have at least two columns
    if df.shape[1] < 2:
        raise ValueError("Calibration CSV must have at least two columns.")
    raw = df.iloc[:, 0].values.astype(np.float64)
    temp = df.iloc[:, 1].values.astype(np.float64)
    
    # Sort by raw values (required by numpy.interp)
    # Ensure raw is a numpy array (not pandas Series) for argsort
    raw = np.asarray(raw)
    temp = np.asarray(temp)
    sort_idx = np.argsort(raw)
    raw = raw[sort_idx]
    temp = temp[sort_idx]
    
    return raw, temp

# ============================================================================
# .RAVI READING (from example.py)
# ============================================================================

def read_ravi(file_path):
    """
    Read .ravi file and return raw data frames.
    
    Uses OpenCV VideoCapture to read all frames as int16 raw values.
    Returns 3D numpy array of shape (num_frames, height-1, width) because
    the first row is dropped (as in example.py).
    """
    reader = cv2.VideoCapture(file_path)
    reader.set(cv2.CAP_PROP_FORMAT, -1)  # raw data
    
    if not reader.isOpened():
        raise IOError(f"Error opening video file: {file_path}")
    
    num_frames = int(reader.get(cv2.CAP_PROP_FRAME_COUNT))
    width = int(reader.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(reader.get(cv2.CAP_PROP_FRAME_HEIGHT))
    
    frames = []
    for frame_idx in range(num_frames):
        reader.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, data = reader.read()
        if not ret:
            break
        # Convert to int16 and drop first row (as in example.py)
        img = data.view(np.int16).reshape(height, width)[1:, :]
        frames.append(img)
    
    reader.release()
    return np.array(frames, dtype=np.int16)

# ============================================================================
# CALIBRATION MAPPING
# ============================================================================

def calibrate_frames(raw_frames, raw_vals, temp_vals):
    """
    Convert raw frames to temperature using linear interpolation.
    
    Parameters:
        raw_frames : ndarray (num_frames, height, width) of raw sensor values
        raw_vals   : sorted 1D array of raw calibration points
        temp_vals  : corresponding temperature values
    
    Returns:
        temp_frames : ndarray (num_frames, height, width) of temperature values
    """
    # Flatten for vectorized interpolation
    shape = raw_frames.shape
    flat = raw_frames.reshape(-1)
    # numpy.interp expects xp (raw_vals) strictly increasing
    temp_flat = np.interp(flat, raw_vals, temp_vals, left=np.nan, right=np.nan)
    return temp_flat.reshape(shape)

# ============================================================================
# EXPORT FUNCTIONS
# ============================================================================

def export_h5(temperature_frames, output_path):
    """
    Save all temperature frames to a single H5 file.
    
    Dataset name: 'temperature'
    """
    with h5py.File(output_path, 'w') as h5f:
        h5f.create_dataset('temperature', data=temperature_frames, compression='gzip')
    print(f"H5 file saved: {output_path}")

def export_csvs(temperature_frames, output_dir):
    """
    Save each frame as a separate CSV file.
    
    Files named frame_001.csv, frame_002.csv, ...
    """
    os.makedirs(output_dir, exist_ok=True)
    num_frames = temperature_frames.shape[0]
    for i in tqdm(range(num_frames), desc="Exporting CSVs"):
        frame = temperature_frames[i]
        csv_path = os.path.join(output_dir, f"frame_{i+1:03d}.csv")
        np.savetxt(csv_path, frame, delimiter=',', fmt='%.3f')
    print(f"CSV frames saved in: {output_dir}")

def export_images(temperature_frames, output_dir, vmin=None, vmax=None, cmap='magma'):
    """
    Generate PNG images for each frame using a global colormap.
    
    If vmin/vmax are not provided, compute global min/max across all frames.
    Creates a separate horizontal colormap image (colormap.png).
    """
    os.makedirs(output_dir, exist_ok=True)
    
    # Determine global min/max
    if vmin is None or vmax is None:
        vmin = np.nanmin(temperature_frames)
        vmax = np.nanmax(temperature_frames)
        print(f"Global temperature range: {vmin:.3f} to {vmax:.3f}")
    
    num_frames = temperature_frames.shape[0]
    for i in tqdm(range(num_frames), desc="Exporting PNGs"):
        frame = temperature_frames[i]
        fig, ax = plt.subplots(figsize=(8, 6))
        im = ax.imshow(frame, cmap=cmap, vmin=vmin, vmax=vmax)
        ax.axis('off')
        # No colorbar on individual images
        png_path = os.path.join(output_dir, f"frame_{i+1:03d}.png")
        plt.savefig(png_path, dpi=150, bbox_inches='tight')
        plt.close(fig)
    
    # Create a standalone horizontal colormap
    fig, ax = plt.subplots(figsize=(6, 1))
    norm = matplotlib.colors.Normalize(vmin=vmin, vmax=vmax)
    sm = matplotlib.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = plt.colorbar(sm, cax=ax, orientation='horizontal')
    cbar.set_label('Temperature (°C)', labelpad=10)
    colormap_path = os.path.join(output_dir, "colormap.png")
    plt.savefig(colormap_path, dpi=150, bbox_inches='tight')
    plt.close(fig)
    print(f"Images saved in: {output_dir}")
    print(f"Colormap saved: {colormap_path}")
    
    return vmin, vmax

# ============================================================================
# MAIN PIPELINE
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="Convert .ravi to temperature data.")
    parser.add_argument("--input", default=".",
                        help="Directory or file path to process (default: current folder). "
                             "If a directory, all .ravi files inside will be processed. "
                             "If a file, only that .ravi file is processed.")
    parser.add_argument("--output-dir", default="output",
                        help="Directory for exported files (default: output)")
    parser.add_argument("--vmin", type=float, default=24.5,
                        help="Minimum temperature for colormap (default: 24.5)")
    parser.add_argument("--vmax", type=float, default=236.1,
                        help="Maximum temperature for colormap (default: 236.1)")
    parser.add_argument("--use-global-range", action="store_true",
                        help="Compute global min/max from data (overrides --vmin/--vmax)")
    parser.add_argument("--no-csv", action="store_true",
                        help="Skip CSV export")
    parser.add_argument("--no-png", action="store_true",
                        help="Skip PNG image export")
    parser.add_argument("--cmap", default="magma",
                        help="Colormap for PNG images (default: magma)")
    parser.add_argument("--frame-start", type=int, default=0,
                        help="Start frame index (0-based, inclusive)")
    parser.add_argument("--frame-end", type=int, default=-1,
                        help="End frame index (0-based, exclusive, -1 for all frames)")
    args = parser.parse_args()
    
    # Determine input type
    if os.path.isfile(args.input):
        # Single file
        if not args.input.lower().endswith('.ravi'):
            print(f"Error: Input file '{args.input}' is not a .ravi file.")
            sys.exit(1)
        ravi_files = [args.input]
    else:
        # Directory - find all .ravi files recursively
        if not os.path.isdir(args.input):
            print(f"Error: Input path '{args.input}' is neither a file nor a directory.")
            sys.exit(1)
        ravi_files = sorted(glob.glob(os.path.join(args.input, "**", "*.ravi"), recursive=True))
        if not ravi_files:
            print(f"No .ravi files found in directory: {args.input}")
            sys.exit(1)
    
    print(f"Found {len(ravi_files)} .ravi file(s):")
    for f in ravi_files:
        print(f"  {f}")
    
    # Load calibration
    print("Loading calibration...")
    raw_vals, temp_vals = load_calibration()
    print(f"Calibration loaded: {len(raw_vals)} points")
    
    # Process each .ravi file
    for ravi_path in ravi_files:
        print(f"\nProcessing: {ravi_path}")
        base_name = os.path.splitext(os.path.basename(ravi_path))[0]
        out_dir = os.path.join(args.output_dir, base_name)
        os.makedirs(out_dir, exist_ok=True)
        
        # Read .ravi file
        print("Reading .ravi file...")
        raw_frames = read_ravi(ravi_path)
        num_frames, height, width = raw_frames.shape
        print(f"Loaded {num_frames} frames, each {height}x{width}")
        
        # Apply frame range
        frame_end = args.frame_end if args.frame_end >= 0 else num_frames
        if args.frame_start != 0 or frame_end != num_frames:
            if args.frame_start < 0 or args.frame_start >= num_frames:
                print(f"Warning: frame-start {args.frame_start} out of range, using 0")
                frame_start = 0
            else:
                frame_start = args.frame_start
            if frame_end <= frame_start or frame_end > num_frames:
                print(f"Warning: frame-end {frame_end} invalid, using {num_frames}")
                frame_end = num_frames
            raw_frames = raw_frames[frame_start:frame_end]
            print(f"Selected frames {frame_start} to {frame_end-1} ({len(raw_frames)} frames)")
        
        # Calibrate
        print("Calibrating raw values to temperature...")
        temp_frames = calibrate_frames(raw_frames, raw_vals, temp_vals)
        
        # Determine vmin/vmax
        if args.use_global_range:
            vmin = np.nanmin(temp_frames)
            vmax = np.nanmax(temp_frames)
            print(f"Using global range from data: {vmin:.3f} to {vmax:.3f}")
        else:
            vmin = args.vmin
            vmax = args.vmax
            print(f"Using specified range: {vmin:.3f} to {vmax:.3f}")
        
        # Export H5 (always)
        h5_path = os.path.join(out_dir, f"{base_name}_temperature.h5")
        export_h5(temp_frames, h5_path)
        
        # Export CSVs (optional)
        csv_dir = None
        if not args.no_csv:
            csv_dir = os.path.join(out_dir, "csv_frames")
            export_csvs(temp_frames, csv_dir)
        else:
            print("Skipping CSV export (--no-csv specified)")
        
        # Export PNGs with colorbar (optional)
        png_dir = None
        if not args.no_png:
            png_dir = os.path.join(out_dir, "png_frames")
            export_images(temp_frames, png_dir, vmin=vmin, vmax=vmax, cmap=args.cmap)
        else:
            print("Skipping PNG export (--no-png specified)")
        
        print(f"\n=== Conversion complete for {base_name} ===")
        print(f"Output directory: {out_dir}")
        print(f"  - H5 file: {h5_path}")
        if csv_dir:
            print(f"  - CSV frames: {csv_dir}")
        if png_dir:
            print(f"  - PNG frames: {png_dir}")
            print(f"  - Colorbar: {png_dir}/colorbar.png")
        print(f"Temperature range used: {vmin:.3f} to {vmax:.3f}")
    
    print("\n=== All files processed ===")

if __name__ == "__main__":
    main()
