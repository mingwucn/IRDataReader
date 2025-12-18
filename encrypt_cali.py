#!/usr/bin/env python3
"""
encrypt_cali.py - Encrypt calibration CSV to binary file.

Generates a symmetric Fernet key, reads cali.csv, encrypts its content,
and saves as cali.bin. Prints the key to stdout for manual insertion into main.py.

Usage:
    python encrypt_cali.py
"""

import os
import sys
from cryptography.fernet import Fernet

def main():
    # Paths
    csv_path = "cali.csv"
    bin_path = "cali.bin"
    
    # Check if calibration CSV exists
    if not os.path.exists(csv_path):
        print(f"Error: {csv_path} not found in current directory.")
        sys.exit(1)
    
    # Generate a new Fernet key
    key = Fernet.generate_key()
    cipher = Fernet(key)
    
    # Read the entire CSV as bytes
    with open(csv_path, "rb") as f:
        csv_data = f.read()
    
    # Encrypt the data
    encrypted_data = cipher.encrypt(csv_data)
    
    # Write encrypted data to binary file
    with open(bin_path, "wb") as f:
        f.write(encrypted_data)
    
    print(f"Encrypted calibration saved to {bin_path}")
    print("\n=== KEY (copy this into main.py) ===")
    print(key.decode('utf-8'))
    print("=====================================")
    print("\nNote: Keep this key secret. It will be hardcoded in main.py for decryption.")

if __name__ == "__main__":
    main()
