# Training Service

VLA training pipeline with active learning and synthetic data generation.

## Overview

The Training Service fine-tunes Octo VLA models using logged robot data and synthetically generated augmentations.

## Features

- **Octo VLA fine-tuning**: Fine-tune pretrained Octo models on robot-specific tasks
- **MCAP dataset loader**: Load training data from MCAP log files
- **Synthetic augmentation**: Generate additional training data by ray-casting from TSDF
- **Active learning**: Automatically trigger training when novel scenes detected
- **Experiment tracking**: Integration with Weights & Biases and TensorBoard

## Running the Service

### Using Docker

```bash
docker run --gpus all \
  -v /data/mcap:/data/mcap \
  -v /data/models:/data/models \
  -e ZENOH_ROUTER=tcp/server:7447 \
  robotics/training:latest
```

### Running Locally

```bash
cd services/training
pip install -r requirements.txt
python src/main.py
```

## Data Flow

```
MCAP Logs (from robots)
     ↓
MCAP Dataset Loader
     ↓
Synthetic Data Generator (ray-cast from TSDF)
     ↓
Training Loop (Octo fine-tuning)
     ↓
Model Checkpoints → Deploy to robots
```

## Active Learning

The service monitors `/logging/events` for novel scenes:

1. Logging service detects high-entropy VLA output or novel geometry
2. Publishes event to `/logging/events`
3. Training service accumulates events
4. When threshold reached, automatically triggers training run
5. Fine-tuned model improves on novel scenarios

## Synthetic Data Generation

Key innovation: Generate training data by "re-viewing" real logs from different poses.

1. Load MCAP log with TSDF and robot trajectory
2. For each frame:
   - Get TSDF voxel grid
   - Randomly offset camera pose (±0.5m, ±15°)
   - Ray-cast depth image from new pose
   - Use same action label (action should be similar from nearby poses)
3. Result: 5x more training data without collecting more logs

This makes the VLA robust to camera pose variations.

## Configuration

See `config/default.yaml`:

- Model settings (Octo backbone, checkpoint paths)
- Training hyperparameters (batch size, learning rate, epochs)
- Data settings (MCAP path, train/val split)
- Synthetic generation (augmentation factor, offset ranges)
- Active learning thresholds
- Experiment tracking (W&B, TensorBoard)

## Input Topics

### Logging Events
- **Topic**: `/logging/events`
- **Type**: LogEvent
- **Description**: Novel scenes for active learning

## Training Pipeline

### 1. Dataset Preparation

```python
# Load MCAP files
dataset = MCAPDataset(mcap_path="/data/mcap")

# Generate synthetic augmentations
synthetic_gen = SyntheticDataGenerator(config)
augmented_dataset = synthetic_gen.generate(dataset)
```

### 2. Model Loading

```python
# Load pretrained Octo
from octo.model import OctoModel
model = OctoModel.load_pretrained("octo-base")

# Add custom action head for robot-specific actions
model.add_action_head(action_dim=6)  # pan, tilt, base_vel, etc.
```

### 3. Training

```python
for epoch in range(num_epochs):
    for batch in dataloader:
        # Forward pass
        predictions = model(batch["observation"])
        loss = compute_loss(predictions, batch["action"])
        
        # Backward pass
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    
    # Save checkpoint
    save_checkpoint(epoch)
```

### 4. Deployment

```python
# Export trained model
torch.save(model.state_dict(), "/data/models/octo_finetuned.pth")

# Model can be deployed to robots for inference
```

## Environment Variables

- `ZENOH_ROUTER`: Zenoh router address
- `MCAP_PATH`: Path to MCAP log files (default: /data/mcap)
- `MODEL_OUTPUT_PATH`: Where to save trained models (default: /data/models)
- `WANDB_API_KEY`: Weights & Biases API key (for experiment tracking)

## Performance Notes

- Training on GPU is highly recommended
- Batch size should be adjusted based on available VRAM
- Synthetic generation is CPU-intensive (use multi-core)
- MCAP loading can be slow for large files (use SSD storage)

## Hardware Requirements

- **GPU**: Required for training (CUDA-capable)
- **RAM**: 64GB recommended for large datasets
- **Storage**: SSD recommended for MCAP files
- **Compute**: Can run on server, cloud, or Jetson (with reduced batch size)
