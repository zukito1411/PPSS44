"""Verify the complete matched FEX distribution before starting Gradle."""
from pathlib import Path
import sys
from verify import runtime

root = Path(sys.argv[1])
runtime((root/"manifest.json").read_bytes(), (root/"runtime.zip").read_bytes(),
        (root.parent/"jniLibs/arm64-v8a/libbachata_host_loader.so").read_bytes())
