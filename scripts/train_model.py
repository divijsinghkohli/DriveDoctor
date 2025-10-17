#!/usr/bin/env python3
"""
Train the DriveDoctor SSD health prediction model
"""

import sys
import os
import json
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader, random_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
from tqdm import tqdm

# Add backend to path
sys.path.append(os.path.join(os.path.dirname(__file__), '..', 'backend'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from backend.models.ssd_health_model import SSDHealthCNN, SSDTrainingPipeline

class SSDDataset(Dataset):
    """PyTorch dataset for SSD telemetry data"""
    
    def __init__(self, telemetry_data, labels, sequence_length=100):
        self.telemetry_data = telemetry_data
        self.labels = labels
        self.sequence_length = sequence_length
        
        # Group by drive_id to create sequences
        self.sequences = []
        self.sequence_labels = []
        
        df = pd.DataFrame(telemetry_data)
        for drive_id in df['drive_id'].unique():
            drive_data = df[df['drive_id'] == drive_id].sort_values('timestamp')
            
            if len(drive_data) >= sequence_length:
                # Take the last sequence_length points
                sequence = drive_data.tail(sequence_length)
                
                # Extract features
                features = sequence[[
                    'iops_read', 'iops_write', 'latency_read_us', 'latency_write_us',
                    'temperature_c', 'wear_leveling_pct', 'error_count',
                    'power_consumption_w', 'bad_blocks', 'reallocated_sectors'
                ]].values
                
                # Get the label (most common label for this drive)
                drive_labels = [labels[i] for i in range(len(telemetry_data)) 
                              if telemetry_data[i]['drive_id'] == drive_id]
                label = max(set(drive_labels), key=drive_labels.count)
                
                self.sequences.append(features)
                self.sequence_labels.append(label)
    
    def __len__(self):
        return len(self.sequences)
    
    def __getitem__(self, idx):
        sequence = torch.FloatTensor(self.sequences[idx])
        label = torch.LongTensor([self.sequence_labels[idx]])
        return sequence, label.squeeze()

class ModelTrainer:
    """Train the SSD health prediction model"""
    
    def __init__(self, data_dir="data", model_dir="models"):
        self.data_dir = data_dir
        self.model_dir = model_dir
        # Better device detection for Mac MPS
        if torch.cuda.is_available():
            device = "cuda"
        elif hasattr(torch.backends, 'mps') and torch.backends.mps.is_available():
            device = "mps"  # Apple Silicon GPU acceleration
        else:
            device = "cpu"
        
        self.device = torch.device(device)
        
        os.makedirs(model_dir, exist_ok=True)
        
    def load_training_data(self):
        """Load training data"""
        print("📊 Loading training data...")
        
        # Load telemetry data
        with open(f"{self.data_dir}/training_telemetry.json", "r") as f:
            self.telemetry_data = json.load(f)
        
        # Load labels
        self.labels = np.load(f"{self.data_dir}/training_labels.npy")
        
        # Load metadata
        with open(f"{self.data_dir}/training_metadata.json", "r") as f:
            self.metadata = json.load(f)
        
        print(f"Loaded {len(self.telemetry_data)} telemetry samples")
        print(f"Health distribution: {self.metadata}")
        
    def create_datasets(self):
        """Create train/validation datasets"""
        print("🔄 Creating datasets...")
        
        # Create dataset
        dataset = SSDDataset(self.telemetry_data, self.labels)
        
        # Split into train/validation
        train_size = int(0.8 * len(dataset))
        val_size = len(dataset) - train_size
        
        train_dataset, val_dataset = random_split(
            dataset, [train_size, val_size],
            generator=torch.Generator().manual_seed(42)
        )
        
        # Create data loaders
        self.train_loader = DataLoader(
            train_dataset, batch_size=32, shuffle=True, num_workers=2
        )
        self.val_loader = DataLoader(
            val_dataset, batch_size=32, shuffle=False, num_workers=2
        )
        
        print(f"Training samples: {len(train_dataset)}")
        print(f"Validation samples: {len(val_dataset)}")
        
    def train_model(self, epochs=50):
        """Train the model"""
        print("🧠 Training model...")
        
        # Create model
        self.model = SSDHealthCNN(
            input_features=10,
            sequence_length=100,
            hidden_dim=128,
            num_classes=3,
            dropout_rate=0.3
        ).to(self.device)
        
        # Create training pipeline
        self.training_pipeline = SSDTrainingPipeline(self.model, learning_rate=1e-4)
        
        # Training history
        train_losses = []
        val_losses = []
        val_accuracies = []
        
        print(f"Training on {self.device}")
        print(f"Model parameters: {sum(p.numel() for p in self.model.parameters())}")
        
        # Create progress bar for epochs
        epoch_pbar = tqdm(range(epochs), desc="Training Model", unit="epoch")
        
        for epoch in epoch_pbar:
            # Training
            train_loss = self.training_pipeline.train_epoch(self.train_loader)
            train_losses.append(train_loss)
            
            # Validation
            val_loss, val_accuracy = self.training_pipeline.validate(self.val_loader)
            val_losses.append(val_loss)
            val_accuracies.append(val_accuracy)
            
            # Learning rate scheduling
            self.training_pipeline.scheduler.step(val_loss)
            
            # Update progress bar with current metrics
            epoch_pbar.set_postfix({
                'Train Loss': f'{train_loss:.4f}',
                'Val Loss': f'{val_loss:.4f}',
                'Val Acc': f'{val_accuracy:.2f}%',
                'LR': f'{self.training_pipeline.optimizer.param_groups[0]["lr"]:.6f}'
            })
            
            if (epoch + 1) % 10 == 0:
                print(f"\nEpoch {epoch+1}/{epochs}:")
                print(f"  Train Loss: {train_loss:.4f}")
                print(f"  Val Loss: {val_loss:.4f}")
                print(f"  Val Accuracy: {val_accuracy:.2f}%")
                print(f"  LR: {self.training_pipeline.optimizer.param_groups[0]['lr']:.6f}")
        
        epoch_pbar.close()
        
        # Save training history
        history = {
            "train_losses": train_losses,
            "val_losses": val_losses,
            "val_accuracies": val_accuracies,
            "epochs": epochs,
            "final_accuracy": val_accuracies[-1]
        }
        
        with open(f"{self.model_dir}/training_history.json", "w") as f:
            json.dump(history, f, indent=2)
        
        return history
    
    def evaluate_model(self):
        """Evaluate the trained model"""
        print("📊 Evaluating model...")
        
        self.model.eval()
        all_predictions = []
        all_labels = []
        
        with torch.no_grad():
            for data, labels in self.val_loader:
                data, labels = data.to(self.device), labels.to(self.device)
                outputs = self.model(data)
                _, predicted = torch.max(outputs, 1)
                
                all_predictions.extend(predicted.cpu().numpy())
                all_labels.extend(labels.cpu().numpy())
        
        # Classification report
        class_names = ["Healthy", "Degrading", "Failing"]
        report = classification_report(
            all_labels, all_predictions, 
            target_names=class_names, 
            output_dict=True
        )
        
        print("\n📈 Classification Report:")
        print(classification_report(all_labels, all_predictions, target_names=class_names))
        
        # Confusion matrix
        cm = confusion_matrix(all_labels, all_predictions)
        
        # Save evaluation results
        evaluation = {
            "classification_report": report,
            "confusion_matrix": cm.tolist(),
            "accuracy": report["accuracy"],
            "macro_avg": report["macro avg"],
            "weighted_avg": report["weighted avg"]
        }
        
        with open(f"{self.model_dir}/evaluation_results.json", "w") as f:
            json.dump(evaluation, f, indent=2)
        
        return evaluation
    
    def save_model(self):
        """Save the trained model"""
        print("💾 Saving model...")
        
        # Save model state
        torch.save(self.model.state_dict(), f"{self.model_dir}/ssd_health_model.pth")
        
        # Save model metadata
        model_info = {
            "model_architecture": "SSDHealthCNN",
            "input_features": 10,
            "sequence_length": 100,
            "hidden_dim": 128,
            "num_classes": 3,
            "dropout_rate": 0.3,
            "trained_at": datetime.now().isoformat(),
            "device": str(self.device),
            "parameters": sum(p.numel() for p in self.model.parameters())
        }
        
        with open(f"{self.model_dir}/model_info.json", "w") as f:
            json.dump(model_info, f, indent=2)
        
        print(f"Model saved to {self.model_dir}/")
    
    def plot_training_history(self, history):
        """Plot training history"""
        print("📊 Creating training plots...")
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5))
        
        # Loss plot
        ax1.plot(history["train_losses"], label="Training Loss")
        ax1.plot(history["val_losses"], label="Validation Loss")
        ax1.set_title("Training and Validation Loss")
        ax1.set_xlabel("Epoch")
        ax1.set_ylabel("Loss")
        ax1.legend()
        ax1.grid(True)
        
        # Accuracy plot
        ax2.plot(history["val_accuracies"], label="Validation Accuracy")
        ax2.set_title("Validation Accuracy")
        ax2.set_xlabel("Epoch")
        ax2.set_ylabel("Accuracy (%)")
        ax2.legend()
        ax2.grid(True)
        
        plt.tight_layout()
        plt.savefig(f"{self.model_dir}/training_history.png", dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"Training plots saved to {self.model_dir}/training_history.png")

def main():
    """Main training function"""
    print("🧠 DriveDoctor Model Training")
    print("=" * 50)
    
    # Initialize trainer
    trainer = ModelTrainer()
    
    # Load data
    trainer.load_training_data()
    
    # Create datasets
    trainer.create_datasets()
    
    # Train model
    history = trainer.train_model(epochs=50)
    
    # Evaluate model
    evaluation = trainer.evaluate_model()
    
    # Save model
    trainer.save_model()
    
    # Plot results
    trainer.plot_training_history(history)
    
    print("\n✅ Model training complete!")
    print(f"Final accuracy: {history['final_accuracy']:.2f}%")
    print(f"Model saved to: {trainer.model_dir}/")

if __name__ == "__main__":
    main()
