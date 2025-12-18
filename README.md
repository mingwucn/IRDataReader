# IRData_Reader

A Python-based tool for converting proprietary `.ravi` video files into scientific temperature data. The tool securely handles calibration data and exports to multiple formats (H5, CSV, PNG) with consistent color mapping.

## Features

- **Secure Calibration**: Calibration data (`cali.csv`) is encrypted to `cali.bin`; only the main script can decrypt it in memory.
- **Flexible Input**: Process a single `.ravi` file or all `.ravi` files in a directory (recursive).
- **Multiple Export Formats**:
  - **H5** (always exported): All frames in a single HDF5 file with dataset `temperature`.
  - **CSV** (optional): Each frame as a separate CSV file (`frame_001.csv`, etc.).
  - **PNG** (optional): Each frame as a PNG image with a global colorbar.
- **Flexible Temperature Range**:
  - Default colormap range: 24.5°C to 236.1°C.
  - Option to compute global min/max from data.
  - Customizable via command-line arguments.
- **Frame Selection**: Specify start and end frames to process a subset.
- **Custom Colormap**: Choose any matplotlib colormap (default: `magma`).

## Installation

1. Clone or download this repository.
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Quick Start

### 1. Calibration

First, encrypt your calibration CSV file (`cali.bin` must be present):


### 2. Convert .ravi Files

Process all `.ravi` files in the current folder with default settings:

```bash
python main.py
```

This will:
- Load calibration from `cali.bin`.
- Read each `.ravi` file.
- Calibrate raw values to temperature using linear interpolation.
- Export H5, CSV, and PNG files to `output/<filename>/`.

## Usage

```bash
python main.py [OPTIONS]
```

### Key Options

| Option | Description | Default |
|--------|-------------|---------|
| `--input` | Directory or file path to process | `.` (current folder) |
| `--output-dir` | Output directory | `output` |
| `--vmin` | Minimum temperature for colormap | `24.5` |
| `--vmax` | Maximum temperature for colormap | `236.1` |
| `--use-global-range` | Compute min/max from data (overrides vmin/vmax) | `False` |
| `--no-csv` | Skip CSV export | `False` |
| `--no-png` | Skip PNG export | `False` |
| `--cmap` | Colormap for PNG images | `magma` |
| `--frame-start` | Start frame index (0‑based) | `0` |
| `--frame-end` | End frame index (‑1 for all) | `-1` |

### Examples

**Process a single file with custom range:**
```bash
python main.py --input "sample.ravi" --vmin 20 --vmax 250
```

**Process all files in a specific directory:**
```bash
python main.py --input "/path/to/data"
```

**Skip CSV, use global temperature range:**
```bash
python main.py --no-csv --use-global-range
```

**Process frames 10‑49 with viridis colormap:**
```bash
python main.py --frame-start 10 --frame-end 50 --cmap viridis
```

**Process only H5 (no CSV, no PNG):**
```bash
python main.py --no-csv --no-png
```

## Output Structure

For each input `.ravi` file, a subdirectory is created:

```
output/
└── <filename>/
    ├── <filename>_temperature.h5          # HDF5 file with all frames
    ├── csv_frames/                        # (if CSV enabled)
    │   ├── frame_001.csv
    │   ├── frame_002.csv
    │   └── ...
    └── png_frames/                        # (if PNG enabled)
        ├── frame_001.png
        ├── frame_002.png
        ├── ...
        └── colorbar.png                   # Standalone colorbar
```

## File Details

- **`main.py`**: Main conversion script.
- **`cali.bin`**: Calibration.
- **`requirements.txt`**: Python dependencies.

## License

This tool is provided as-is for scientific use. Modify as needed for your specific requirements.
