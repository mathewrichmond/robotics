"""
Dataset loader for MCAP log files.
"""

import logging
from pathlib import Path
from typing import Dict, List, Optional
import json


class MCAPDataset:
    """PyTorch dataset that loads from MCAP files."""
    
    def __init__(self, mcap_path: Path, config: Dict):
        """
        Initialize MCAP dataset.
        
        Args:
            mcap_path: Path to directory containing MCAP files
            config: Dataset configuration
        """
        self.mcap_path = Path(mcap_path)
        self.config = config
        self.logger = logging.getLogger("training.mcap_dataset")
        
        # Find all MCAP files
        self.mcap_files = list(self.mcap_path.glob("**/*.mcap"))
        self.logger.info(f"Found {len(self.mcap_files)} MCAP files")
        
        # Dataset samples
        self.samples = []
        
        # Load samples
        self._load_samples()
    
    def _load_samples(self):
        """Load samples from MCAP files."""
        for mcap_file in self.mcap_files:
            try:
                samples = self._load_mcap_file(mcap_file)
                self.samples.extend(samples)
            except Exception as e:
                self.logger.error(f"Error loading {mcap_file}: {e}")
        
        self.logger.info(f"Loaded {len(self.samples)} samples from MCAP files")
    
    def _load_mcap_file(self, mcap_file: Path) -> List[Dict]:
        """
        Load samples from a single MCAP file.
        
        Args:
            mcap_file: Path to MCAP file
        
        Returns:
            List of training samples
        """
        # In real implementation:
        # from mcap.reader import make_reader
        # 
        # samples = []
        # with open(mcap_file, "rb") as f:
        #     reader = make_reader(f)
        #     for schema, channel, message in reader.iter_messages():
        #         # Extract relevant data for training
        #         # - Robot state (from /robot/*/perception/pose)
        #         # - VLA actions (from /robot/*/subsystem/*)
        #         # - TSDF data (from /robot/*/perception/tsdf)
        #         sample = self._parse_message(schema, channel, message)
        #         if sample:
        #             samples.append(sample)
        # 
        # return samples
        
        # Stub for now
        return []
    
    def __len__(self):
        """Get dataset size."""
        return len(self.samples)
    
    def __getitem__(self, idx):
        """
        Get a training sample.
        
        Args:
            idx: Sample index
        
        Returns:
            Dictionary with 'observation' and 'action' keys
        """
        sample = self.samples[idx]
        
        # In real implementation:
        # - Load TSDF voxel data as observation
        # - Load VLA action as target
        # - Apply transforms/augmentations
        
        return {
            "observation": sample.get("observation"),
            "action": sample.get("action"),
        }
    
    def get_train_val_split(self):
        """
        Split dataset into train and validation sets.
        
        Returns:
            Tuple of (train_dataset, val_dataset)
        """
        train_split = self.config["train_split"]
        split_idx = int(len(self.samples) * train_split)
        
        train_samples = self.samples[:split_idx]
        val_samples = self.samples[split_idx:]
        
        self.logger.info(f"Split: {len(train_samples)} train, {len(val_samples)} val")
        
        return train_samples, val_samples
