import os
import hashlib
import json
import logging
import numpy as np
from datetime import datetime
from typing import List, Tuple

logger = logging.getLogger(__name__)

# Default to /app/storage as defined in docker-compose.yml
STORAGE_ROOT = os.getenv("STORAGE_ROOT", "/app/storage")

class StorageService:
    """
    Single source of waveform truth.
    Handles Raw ECG .bin persistence, Float32 conversion, integrity validation, and metadata mapping.
    """

    @staticmethod
    def _get_absolute_path(storage_uri: str) -> str:
        if storage_uri.startswith("/storage/"):
            relative_path = storage_uri[len("/storage/"):]
        else:
            relative_path = storage_uri
        return os.path.join(STORAGE_ROOT, relative_path.replace("/", os.sep))

    @staticmethod
    def validate_ecg_signal(ecg_array: np.ndarray) -> None:
        if ecg_array.size == 0:
            raise ValueError("ECG array is empty")
        if np.isnan(ecg_array).any():
            raise ValueError("ECG array contains NaN values")
        if np.isinf(ecg_array).any():
            raise ValueError("ECG array contains Infinite values")

    @staticmethod
    def save_ecg_signal(session_id: str, ecg_data: List[float], source_sampling_rate: int = 125) -> Tuple[str, str]:
        """
        Converts to Float32, validates, and saves to partitioned storage path.
        Also creates a .meta.json file alongside the binary file.
        Returns the (storage_uri, checksum).
        """
        ecg_array = np.array(ecg_data, dtype=np.float32)
        StorageService.validate_ecg_signal(ecg_array)

        now = datetime.utcnow()
        year_str = now.strftime("%Y")
        month_str = now.strftime("%m")
        day_str = now.strftime("%d")
        
        # storage/YYYY/MM/DD/uuid.bin
        relative_path = os.path.join(year_str, month_str, day_str, f"{session_id}.bin")
        absolute_path = os.path.abspath(os.path.join(STORAGE_ROOT, relative_path))

        # Defense in depth: refuse any resolved path that escapes STORAGE_ROOT,
        # even if an unexpected session_id slipped past schema validation.
        storage_root_abs = os.path.abspath(STORAGE_ROOT)
        if os.path.commonpath([storage_root_abs, absolute_path]) != storage_root_abs:
            raise ValueError("Resolved storage path escapes STORAGE_ROOT")

        meta_absolute_path = absolute_path.replace(".bin", ".meta.json")
        
        try:
            os.makedirs(os.path.dirname(absolute_path), exist_ok=True)
            
            file_bytes = ecg_array.tobytes()
            checksum = hashlib.sha256(file_bytes).hexdigest()
            
            # 1. Save raw binary
            ecg_array.tofile(absolute_path)
            
            # 2. Save metadata JSON
            metadata = {
                "session_id": session_id,
                "sampling_rate": source_sampling_rate,
                "dtype": "float32",
                "sample_count": len(ecg_array),
                "checksum": checksum,
                "created_at": now.isoformat() + "Z",
                "version": "v1"
            }
            with open(meta_absolute_path, "w") as f:
                json.dump(metadata, f, indent=2)

        except PermissionError:
            logger.error(f"Permission denied while saving {absolute_path}")
            raise IOError("Storage permission denied. Check volume mounts.")
        except OSError as e:
            logger.error(f"OS Error while saving {absolute_path}: {e}")
            raise IOError(f"Storage OS error: {e}. Check disk space.")

        storage_uri = f"/storage/{year_str}/{month_str}/{day_str}/{session_id}.bin"
        return storage_uri, checksum

    @staticmethod
    def verify_checksum(storage_uri: str, expected_checksum: str) -> bool:
        """Verifies the integrity of the stored ECG file."""
        absolute_path = StorageService._get_absolute_path(storage_uri)
        if not os.path.exists(absolute_path):
            return False
            
        with open(absolute_path, "rb") as f:
            file_bytes = f.read()
        actual_checksum = hashlib.sha256(file_bytes).hexdigest()
        return actual_checksum == expected_checksum

    @staticmethod
    def load_ecg_signal(storage_uri: str, verify: bool = False, expected_checksum: str = None) -> np.ndarray:
        """
        Loads the ECG signal directly from the binary file into a Float32 numpy array.
        Can optionally verify checksum before loading.
        """
        absolute_path = StorageService._get_absolute_path(storage_uri)
        
        if not os.path.exists(absolute_path):
            raise FileNotFoundError(f"ECG File not found: {absolute_path}")
            
        if verify and expected_checksum:
            if not StorageService.verify_checksum(storage_uri, expected_checksum):
                raise ValueError("ECG file corrupted: Checksum mismatch")

        try:
            # Explicit dtype enforcing
            ecg_array = np.fromfile(absolute_path, dtype=np.float32)
            return ecg_array
        except Exception as e:
            logger.error(f"Failed to load corrupted binary file {absolute_path}: {e}")
            raise IOError(f"Corrupted storage file: {e}")

    @staticmethod
    def delete_ecg_signal(storage_uri: str) -> None:
        """
        Gracefully deletes the .bin and .meta.json file (Used for Rollbacks).
        """
        absolute_path = StorageService._get_absolute_path(storage_uri)
        meta_absolute_path = absolute_path.replace(".bin", ".meta.json")
        
        try:
            if os.path.exists(absolute_path):
                os.remove(absolute_path)
            if os.path.exists(meta_absolute_path):
                os.remove(meta_absolute_path)
        except OSError as e:
            logger.error(f"Rollback deletion failed for {storage_uri}: {e}")
