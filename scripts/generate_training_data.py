#!/usr/bin/env python3
"""
Generate realistic SSD training data for DriveDoctor
Creates synthetic but realistic SSD telemetry with known health outcomes
"""

import numpy as np
import pandas as pd
import json
import random
from datetime import datetime, timedelta
from typing import List, Dict, Tuple
import os

class SSDTrainingDataGenerator:
    """Generate realistic SSD training data with health labels"""
    
    def __init__(self, num_drives: int = 1000, sequence_length: int = 100):
        self.num_drives = num_drives
        self.sequence_length = sequence_length
        self.drives_data = []
        
    def generate_drive_telemetry(self, drive_id: str, health_state: str) -> List[Dict]:
        """Generate telemetry sequence for a single drive"""
        telemetry = []
        base_time = datetime.now() - timedelta(days=30)
        
        # Base parameters based on health state
        if health_state == "Healthy":
            base_iops_read = random.uniform(80000, 120000)
            base_iops_write = random.uniform(60000, 100000)
            base_latency_read = random.uniform(50, 100)
            base_latency_write = random.uniform(100, 200)
            base_temp = random.uniform(35, 50)
            wear_rate = random.uniform(0.001, 0.005)
            error_rate = random.uniform(0.001, 0.01)
        elif health_state == "Degrading":
            base_iops_read = random.uniform(60000, 90000)
            base_iops_write = random.uniform(40000, 80000)
            base_latency_read = random.uniform(100, 200)
            base_latency_write = random.uniform(200, 400)
            base_temp = random.uniform(50, 70)
            wear_rate = random.uniform(0.01, 0.05)
            error_rate = random.uniform(0.01, 0.1)
        else:  # Failing
            base_iops_read = random.uniform(20000, 60000)
            base_iops_write = random.uniform(15000, 50000)
            base_latency_read = random.uniform(200, 500)
            base_latency_write = random.uniform(400, 800)
            base_temp = random.uniform(70, 90)
            wear_rate = random.uniform(0.05, 0.2)
            error_rate = random.uniform(0.1, 0.5)
        
        # Generate sequence
        for i in range(self.sequence_length):
            timestamp = base_time + timedelta(hours=i*6)  # Every 6 hours
            
            # Degradation over time
            degradation_factor = 1 + (i * 0.001)  # Gradual degradation
            
            # Add noise and trends
            iops_read = max(0, base_iops_read * degradation_factor + random.gauss(0, base_iops_read * 0.1))
            iops_write = max(0, base_iops_write * degradation_factor + random.gauss(0, base_iops_write * 0.1))
            latency_read = max(10, base_latency_read * degradation_factor + random.gauss(0, base_latency_read * 0.2))
            latency_write = max(10, base_latency_write * degradation_factor + random.gauss(0, base_latency_write * 0.2))
            temperature = max(20, base_temp + random.gauss(0, 5) + (i * 0.1))
            
            # Wear leveling increases over time
            wear_leveling = min(100, i * wear_rate + random.gauss(0, 1))
            
            # Error count accumulates
            error_count = int(i * error_rate + np.random.poisson(0.1))
            
            # Power consumption correlates with temperature and workload
            power_consumption = 3.5 + (temperature - 35) * 0.1 + random.gauss(0, 0.2)
            
            # Bad blocks appear more frequently in failing drives
            bad_blocks = 0
            if health_state == "Failing" and random.random() < 0.01:
                bad_blocks = random.randint(1, 5)
            elif health_state == "Degrading" and random.random() < 0.001:
                bad_blocks = 1
            
            # Reallocated sectors
            reallocated_sectors = bad_blocks * random.randint(1, 10)
            
            # Health score calculation
            health_score = 100
            health_score -= wear_leveling * 0.5
            health_score -= error_count * 0.1
            health_score -= bad_blocks * 5
            health_score -= (temperature - 50) * 0.5 if temperature > 50 else 0
            health_score = max(0, min(100, health_score))
            
            telemetry_point = {
                "timestamp": timestamp.timestamp(),
                "drive_id": drive_id,
                "iops_read": float(iops_read),
                "iops_write": float(iops_write),
                "latency_read_us": float(latency_read),
                "latency_write_us": float(latency_write),
                "temperature_c": float(temperature),
                "wear_leveling_pct": float(wear_leveling),
                "error_count": error_count,
                "power_consumption_w": float(power_consumption),
                "bad_blocks": bad_blocks,
                "reallocated_sectors": reallocated_sectors,
                "health_score": float(health_score),
                "predicted_failure_days": None
            }
            
            telemetry.append(telemetry_point)
        
        return telemetry
    
    def generate_all_training_data(self) -> Tuple[List[Dict], List[int]]:
        """Generate complete training dataset"""
        all_telemetry = []
        all_labels = []
        
        # Health state distribution
        health_states = ["Healthy"] * 600 + ["Degrading"] * 300 + ["Failing"] * 100
        random.shuffle(health_states)
        
        print(f"Generating training data for {self.num_drives} drives...")
        
        for i in range(self.num_drives):
            drive_id = f"training_ssd_{i:04d}"
            health_state = health_states[i]
            
            # Generate telemetry for this drive
            telemetry = self.generate_drive_telemetry(drive_id, health_state)
            all_telemetry.extend(telemetry)
            
            # Create labels (0=Healthy, 1=Degrading, 2=Failing)
            label = 0 if health_state == "Healthy" else 1 if health_state == "Degrading" else 2
            all_labels.extend([label] * len(telemetry))
            
            if (i + 1) % 100 == 0:
                print(f"Generated data for {i + 1}/{self.num_drives} drives")
        
        return all_telemetry, all_labels
    
    def save_training_data(self, telemetry_data: List[Dict], labels: List[int], output_dir: str = "data"):
        """Save training data to files"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Save as JSON
        with open(f"{output_dir}/training_telemetry.json", "w") as f:
            json.dump(telemetry_data, f, indent=2)
        
        # Save as CSV
        df = pd.DataFrame(telemetry_data)
        df.to_csv(f"{output_dir}/training_telemetry.csv", index=False)
        
        # Save labels
        np.save(f"{output_dir}/training_labels.npy", np.array(labels))
        
        # Save metadata
        metadata = {
            "num_drives": self.num_drives,
            "sequence_length": self.sequence_length,
            "total_samples": len(telemetry_data),
            "healthy_samples": sum(1 for l in labels if l == 0),
            "degrading_samples": sum(1 for l in labels if l == 1),
            "failing_samples": sum(1 for l in labels if l == 2),
            "generated_at": datetime.now().isoformat()
        }
        
        with open(f"{output_dir}/training_metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Training data saved to {output_dir}/")
        print(f"Total samples: {len(telemetry_data)}")
        print(f"Healthy: {metadata['healthy_samples']}")
        print(f"Degrading: {metadata['degrading_samples']}")
        print(f"Failing: {metadata['failing_samples']}")

def main():
    """Generate training data"""
    print("🧠 DriveDoctor Training Data Generator")
    print("=" * 50)
    
    # Generate training data
    generator = SSDTrainingDataGenerator(num_drives=1000, sequence_length=100)
    telemetry_data, labels = generator.generate_all_training_data()
    
    # Save data
    generator.save_training_data(telemetry_data, labels)
    
    print("\n✅ Training data generation complete!")
    print("Ready for model training!")

if __name__ == "__main__":
    main()
