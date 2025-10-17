"""
PyTorch CNN model for SSD health prediction.
Analyzes telemetry sequences to predict drive degradation and failure.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, List, Tuple, Optional
import numpy as np
from dataclasses import dataclass
from tqdm import tqdm


@dataclass
class SSDTelemetry:
    """SSD telemetry data structure"""
    timestamp: float
    iops_read: float
    iops_write: float
    latency_read: float
    latency_write: float
    temperature: float
    wear_leveling: float
    error_count: int
    power_consumption: float
    bad_blocks: int
    reallocated_sectors: int


class SSDHealthCNN(nn.Module):
    """
    CNN model for SSD health prediction using telemetry sequences.
    
    Input: (batch_size, sequence_length, features)
    Output: Health classification (Healthy, Degrading, Failing)
    """
    
    def __init__(
        self,
        input_features: int = 10,
        sequence_length: int = 100,
        hidden_dim: int = 128,
        num_classes: int = 3,
        dropout_rate: float = 0.3
    ):
        super(SSDHealthCNN, self).__init__()
        
        self.input_features = input_features
        self.sequence_length = sequence_length
        self.hidden_dim = hidden_dim
        self.num_classes = num_classes
        
        # 1D Convolutional layers for temporal patterns
        self.conv1 = nn.Conv1d(input_features, 64, kernel_size=3, padding=1)
        self.conv2 = nn.Conv1d(64, 128, kernel_size=3, padding=1)
        self.conv3 = nn.Conv1d(128, 256, kernel_size=3, padding=1)
        
        # Batch normalization
        self.bn1 = nn.BatchNorm1d(64)
        self.bn2 = nn.BatchNorm1d(128)
        self.bn3 = nn.BatchNorm1d(256)
        
        # Pooling
        self.pool = nn.MaxPool1d(kernel_size=2)
        
        # LSTM for sequence modeling
        self.lstm = nn.LSTM(
            input_size=256,
            hidden_size=hidden_dim,
            num_layers=2,
            batch_first=True,
            dropout=dropout_rate,
            bidirectional=True
        )
        
        # Attention mechanism
        self.attention = nn.MultiheadAttention(
            embed_dim=hidden_dim * 2,
            num_heads=8,
            dropout=dropout_rate,
            batch_first=True
        )
        
        # Classification head
        self.classifier = nn.Sequential(
            nn.Linear(hidden_dim * 2, 512),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(512, 256),
            nn.ReLU(),
            nn.Dropout(dropout_rate),
            nn.Linear(256, num_classes)
        )
        
        # Health state mapping
        self.health_states = {
            0: "Healthy",
            1: "Degrading", 
            2: "Failing"
        }
        
    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass through the model.
        
        Args:
            x: Input tensor of shape (batch_size, sequence_length, features)
            
        Returns:
            Logits for health classification
        """
        batch_size, seq_len, features = x.size()
        
        # Reshape for Conv1d: (batch_size, features, sequence_length)
        x = x.transpose(1, 2)
        
        # Convolutional layers
        x = F.relu(self.bn1(self.conv1(x)))
        x = self.pool(x)
        
        x = F.relu(self.bn2(self.conv2(x)))
        x = self.pool(x)
        
        x = F.relu(self.bn3(self.conv3(x)))
        x = self.pool(x)
        
        # Reshape back for LSTM: (batch_size, sequence_length, features)
        x = x.transpose(1, 2)
        
        # LSTM layer
        lstm_out, _ = self.lstm(x)
        
        # Self-attention
        attn_out, _ = self.attention(lstm_out, lstm_out, lstm_out)
        
        # Global average pooling
        pooled = torch.mean(attn_out, dim=1)
        
        # Classification
        logits = self.classifier(pooled)
        
        return logits
    
    def predict_health(self, telemetry_sequence: np.ndarray) -> Dict[str, float]:
        """
        Predict SSD health from telemetry sequence.
        
        Args:
            telemetry_sequence: Array of shape (sequence_length, features)
            
        Returns:
            Dictionary with health prediction and confidence scores
        """
        self.eval()
        
        with torch.no_grad():
            # Convert to tensor and add batch dimension
            x = torch.FloatTensor(telemetry_sequence).unsqueeze(0)
            
            # Get predictions
            logits = self.forward(x)
            probabilities = F.softmax(logits, dim=1)
            
            # Get predicted class and confidence
            predicted_class = torch.argmax(probabilities, dim=1).item()
            confidence = probabilities[0][predicted_class].item()
            
            # Create result dictionary
            result = {
                "predicted_health": self.health_states[predicted_class],
                "confidence": confidence,
                "probabilities": {
                    state: prob.item() 
                    for state, prob in zip(
                        self.health_states.values(), 
                        probabilities[0]
                    )
                }
            }
            
        return result


class SSDTrainingPipeline:
    """Training pipeline for SSD health model"""
    
    def __init__(self, model: SSDHealthCNN, learning_rate: float = 1e-4):
        self.model = model
        self.device = next(model.parameters()).device  # Get device from model
        self.optimizer = torch.optim.Adam(model.parameters(), lr=learning_rate)
        self.criterion = nn.CrossEntropyLoss()
        self.scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            self.optimizer, mode='min', patience=10, factor=0.5
        )
        
    def train_epoch(self, dataloader) -> float:
        """Train for one epoch"""
        self.model.train()
        total_loss = 0.0
        
        # Create progress bar for training batches
        pbar = tqdm(dataloader, desc="Training", leave=False, unit="batch")
        
        for batch_idx, (data, targets) in enumerate(pbar):
            self.optimizer.zero_grad()
            
            # Move data to the correct device
            data = data.to(self.device)
            targets = targets.to(self.device)
            
            outputs = self.model(data)
            loss = self.criterion(outputs, targets)
            
            loss.backward()
            self.optimizer.step()
            
            total_loss += loss.item()
            
            # Update progress bar with current loss
            pbar.set_postfix({'Loss': f'{loss.item():.4f}'})
            
        pbar.close()
        return total_loss / len(dataloader)
    
    def validate(self, dataloader) -> Tuple[float, float]:
        """Validate the model"""
        self.model.eval()
        total_loss = 0.0
        correct = 0
        total = 0
        
        # Create progress bar for validation batches
        pbar = tqdm(dataloader, desc="Validation", leave=False, unit="batch")
        
        with torch.no_grad():
            for data, targets in pbar:
                # Move data to the correct device
                data = data.to(self.device)
                targets = targets.to(self.device)
                
                outputs = self.model(data)
                loss = self.criterion(outputs, targets)
                
                total_loss += loss.item()
                _, predicted = torch.max(outputs.data, 1)
                total += targets.size(0)
                correct += (predicted == targets).sum().item()
                
                # Update progress bar with current metrics
                accuracy = 100 * correct / total if total > 0 else 0
                pbar.set_postfix({
                    'Loss': f'{loss.item():.4f}',
                    'Acc': f'{accuracy:.2f}%'
                })
                
        pbar.close()
        accuracy = 100 * correct / total
        avg_loss = total_loss / len(dataloader)
        
        return avg_loss, accuracy


def create_model(
    input_features: int = 10,
    sequence_length: int = 100,
    hidden_dim: int = 128,
    num_classes: int = 3
) -> SSDHealthCNN:
    """Create and initialize SSD health model"""
    model = SSDHealthCNN(
        input_features=input_features,
        sequence_length=sequence_length,
        hidden_dim=hidden_dim,
        num_classes=num_classes
    )
    
    # Initialize weights
    def init_weights(m):
        if isinstance(m, nn.Linear):
            torch.nn.init.xavier_uniform_(m.weight)
            m.bias.data.fill_(0.01)
        elif isinstance(m, nn.Conv1d):
            torch.nn.init.kaiming_normal_(m.weight, mode='fan_out', nonlinearity='relu')
            
    model.apply(init_weights)
    
    return model


def load_model(model_path: str, device: str = 'cpu') -> SSDHealthCNN:
    """Load trained model from file"""
    model = create_model()
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.eval()
    return model


def save_model(model: SSDHealthCNN, model_path: str):
    """Save trained model to file"""
    torch.save(model.state_dict(), model_path)
