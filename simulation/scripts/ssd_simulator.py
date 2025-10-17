"""
SSD Telemetry Simulation Engine
Generates synthetic SSD telemetry data using fio and custom algorithms.
"""

import asyncio
import json
import time
import random
import numpy as np
import subprocess
import tempfile
import os
from typing import Dict, List, Optional, AsyncGenerator
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
import aiohttp
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class SSDMetrics:
    """SSD telemetry metrics"""
    timestamp: float
    drive_id: str
    iops_read: float
    iops_write: float
    latency_read_us: float
    latency_write_us: float
    temperature_c: float
    wear_leveling_pct: float
    error_count: int
    power_consumption_w: float
    bad_blocks: int
    reallocated_sectors: int
    health_score: float
    predicted_failure_days: Optional[int] = None


class SSDSimulator:
    """Simulates SSD behavior and generates telemetry data"""
    
    def __init__(
        self,
        drive_id: str,
        api_url: str = "http://localhost:8000",
        simulation_mode: str = "continuous"
    ):
        self.drive_id = drive_id
        self.api_url = api_url
        self.simulation_mode = simulation_mode
        self.is_running = False
        
        # SSD characteristics
        self.base_iops_read = random.uniform(80000, 120000)
        self.base_iops_write = random.uniform(60000, 100000)
        self.base_latency_read = random.uniform(50, 150)
        self.base_latency_write = random.uniform(100, 300)
        self.base_temperature = random.uniform(35, 45)
        self.base_power = random.uniform(3.5, 6.0)
        
        # Degradation parameters
        self.wear_leveling = 0.0
        self.error_count = 0
        self.bad_blocks = 0
        self.reallocated_sectors = 0
        self.health_score = 100.0
        
        # Workload patterns
        self.workload_patterns = [
            "sequential_read",
            "sequential_write", 
            "random_read",
            "random_write",
            "mixed_workload"
        ]
        
    def generate_workload_config(self, pattern: str) -> str:
        """Generate fio configuration for specific workload pattern"""
        configs = {
            "sequential_read": {
                "rw": "read",
                "bs": "4k",
                "ioengine": "libaio",
                "direct": 1,
                "iodepth": 32,
                "runtime": 10
            },
            "sequential_write": {
                "rw": "write",
                "bs": "4k", 
                "ioengine": "libaio",
                "direct": 1,
                "iodepth": 32,
                "runtime": 10
            },
            "random_read": {
                "rw": "randread",
                "bs": "4k",
                "ioengine": "libaio", 
                "direct": 1,
                "iodepth": 16,
                "runtime": 10
            },
            "random_write": {
                "rw": "randwrite",
                "bs": "4k",
                "ioengine": "libaio",
                "direct": 1, 
                "iodepth": 16,
                "runtime": 10
            },
            "mixed_workload": {
                "rw": "rw",
                "bs": "4k",
                "ioengine": "libaio",
                "direct": 1,
                "iodepth": 16,
                "runtime": 10,
                "rwmixread": 70
            }
        }
        
        return configs.get(pattern, configs["mixed_workload"])
    
    async def run_fio_benchmark(self, pattern: str) -> Dict[str, float]:
        """Run fio benchmark and extract metrics"""
        config = self.generate_workload_config(pattern)
        
        # Create temporary fio config file
        with tempfile.NamedTemporaryFile(mode='w', suffix='.fio', delete=False) as f:
            for key, value in config.items():
                f.write(f"{key}={value}\n")
            f.write(f"filename=/tmp/test_file_{self.drive_id}\n")
            f.write("size=1G\n")
            config_file = f.name
        
        try:
            # Run fio
            result = subprocess.run(
                ["fio", config_file],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            # Parse fio output
            metrics = self.parse_fio_output(result.stdout)
            return metrics
            
        except subprocess.TimeoutExpired:
            logger.warning(f"Fio benchmark timed out for drive {self.drive_id}")
            return self.generate_synthetic_metrics(pattern)
        except Exception as e:
            logger.error(f"Fio benchmark failed: {e}")
            return self.generate_synthetic_metrics(pattern)
        finally:
            os.unlink(config_file)
    
    def parse_fio_output(self, output: str) -> Dict[str, float]:
        """Parse fio output to extract performance metrics"""
        metrics = {}
        
        lines = output.split('\n')
        for line in lines:
            if 'read:' in line and 'IOPS=' in line:
                # Extract read IOPS
                iops_start = line.find('IOPS=') + 5
                iops_end = line.find(',', iops_start)
                if iops_end == -1:
                    iops_end = line.find(' ', iops_start)
                if iops_end != -1:
                    metrics['iops_read'] = float(line[iops_start:iops_end])
            
            elif 'write:' in line and 'IOPS=' in line:
                # Extract write IOPS
                iops_start = line.find('IOPS=') + 5
                iops_end = line.find(',', iops_start)
                if iops_end == -1:
                    iops_end = line.find(' ', iops_start)
                if iops_end != -1:
                    metrics['iops_write'] = float(line[iops_start:iops_end])
            
            elif 'read:' in line and 'lat' in line:
                # Extract read latency
                lat_start = line.find('lat (usec):') + 12
                lat_end = line.find('avg=', lat_start)
                if lat_end != -1:
                    avg_start = lat_end + 4
                    avg_end = line.find(',', avg_start)
                    if avg_end == -1:
                        avg_end = line.find(' ', avg_start)
                    if avg_end != -1:
                        metrics['latency_read_us'] = float(line[avg_start:avg_end])
            
            elif 'write:' in line and 'lat' in line:
                # Extract write latency
                lat_start = line.find('lat (usec):') + 12
                lat_end = line.find('avg=', lat_start)
                if lat_end != -1:
                    avg_start = lat_end + 4
                    avg_end = line.find(',', avg_start)
                    if avg_end == -1:
                        avg_end = line.find(' ', avg_start)
                    if avg_end != -1:
                        metrics['latency_write_us'] = float(line[avg_start:avg_end])
        
        return metrics
    
    def generate_synthetic_metrics(self, pattern: str) -> Dict[str, float]:
        """Generate synthetic metrics when fio is not available"""
        # Base metrics with some variation
        base_variation = random.uniform(0.8, 1.2)
        
        metrics = {
            'iops_read': self.base_iops_read * base_variation,
            'iops_write': self.base_iops_write * base_variation,
            'latency_read_us': self.base_latency_read * base_variation,
            'latency_write_us': self.base_latency_write * base_variation
        }
        
        # Pattern-specific adjustments
        if pattern == "sequential_read":
            metrics['iops_read'] *= 1.2
            metrics['latency_read_us'] *= 0.8
        elif pattern == "sequential_write":
            metrics['iops_write'] *= 1.1
            metrics['latency_write_us'] *= 0.9
        elif pattern == "random_read":
            metrics['iops_read'] *= 0.7
            metrics['latency_read_us'] *= 1.3
        elif pattern == "random_write":
            metrics['iops_write'] *= 0.6
            metrics['latency_write_us'] *= 1.5
        
        return metrics
    
    def simulate_degradation(self) -> None:
        """Simulate SSD degradation over time"""
        # Increase wear leveling
        self.wear_leveling += random.uniform(0.001, 0.01)
        self.wear_leveling = min(self.wear_leveling, 100.0)
        
        # Increase error count based on wear
        if random.random() < self.wear_leveling * 0.01:
            self.error_count += random.randint(1, 5)
        
        # Bad blocks appear with higher probability as wear increases
        if random.random() < self.wear_leveling * 0.005:
            self.bad_blocks += 1
            self.reallocated_sectors += random.randint(1, 10)
        
        # Update health score
        health_factors = [
            max(0, 100 - self.wear_leveling),
            max(0, 100 - (self.error_count * 0.1)),
            max(0, 100 - (self.bad_blocks * 2)),
            max(0, 100 - (self.reallocated_sectors * 0.5))
        ]
        self.health_score = np.mean(health_factors)
        
        # Degrade performance based on health
        degradation_factor = max(0.5, self.health_score / 100.0)
        self.base_iops_read *= degradation_factor
        self.base_iops_write *= degradation_factor
        self.base_latency_read /= degradation_factor
        self.base_latency_write /= degradation_factor
    
    def generate_telemetry(self, fio_metrics: Dict[str, float]) -> SSDMetrics:
        """Generate complete telemetry from fio metrics"""
        # Apply degradation
        self.simulate_degradation()
        
        # Temperature varies with workload
        temp_variation = random.uniform(-2, 8)
        current_temp = self.base_temperature + temp_variation
        
        # Power consumption correlates with temperature and workload
        power_variation = (current_temp - self.base_temperature) * 0.1
        current_power = self.base_power + power_variation
        
        # Calculate predicted failure days
        failure_days = None
        if self.health_score < 20:
            failure_days = random.randint(1, 30)
        elif self.health_score < 50:
            failure_days = random.randint(30, 180)
        
        return SSDMetrics(
            timestamp=time.time(),
            drive_id=self.drive_id,
            iops_read=fio_metrics.get('iops_read', self.base_iops_read),
            iops_write=fio_metrics.get('iops_write', self.base_iops_write),
            latency_read_us=fio_metrics.get('latency_read_us', self.base_latency_read),
            latency_write_us=fio_metrics.get('latency_write_us', self.base_latency_write),
            temperature_c=current_temp,
            wear_leveling_pct=self.wear_leveling,
            error_count=self.error_count,
            power_consumption_w=current_power,
            bad_blocks=self.bad_blocks,
            reallocated_sectors=self.reallocated_sectors,
            health_score=self.health_score,
            predicted_failure_days=failure_days
        )
    
    async def send_telemetry(self, metrics: SSDMetrics) -> bool:
        """Send telemetry data to API"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"{self.api_url}/api/telemetry",
                    json=asdict(metrics),
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    return response.status == 200
        except Exception as e:
            logger.error(f"Failed to send telemetry: {e}")
            return False
    
    async def run_simulation_cycle(self) -> None:
        """Run one simulation cycle"""
        # Select random workload pattern
        pattern = random.choice(self.workload_patterns)
        
        # Run benchmark
        fio_metrics = await self.run_fio_benchmark(pattern)
        
        # Generate telemetry
        telemetry = self.generate_telemetry(fio_metrics)
        
        # Send to API
        success = await self.send_telemetry(telemetry)
        
        if success:
            logger.info(f"Drive {self.drive_id}: Health={telemetry.health_score:.1f}%, "
                       f"IOPS_R={telemetry.iops_read:.0f}, IOPS_W={telemetry.iops_write:.0f}")
        else:
            logger.warning(f"Failed to send telemetry for drive {self.drive_id}")
    
    async def start_simulation(self, interval: float = 30.0) -> None:
        """Start continuous simulation"""
        self.is_running = True
        logger.info(f"Starting simulation for drive {self.drive_id} (interval: {interval}s)")
        
        while self.is_running:
            try:
                await self.run_simulation_cycle()
                await asyncio.sleep(interval)
            except Exception as e:
                logger.error(f"Simulation error for drive {self.drive_id}: {e}")
                await asyncio.sleep(interval)
    
    def stop_simulation(self) -> None:
        """Stop simulation"""
        self.is_running = False
        logger.info(f"Stopped simulation for drive {self.drive_id}")


class MultiDriveSimulator:
    """Manages multiple SSD simulators"""
    
    def __init__(self, api_url: str = "http://localhost:8000"):
        self.api_url = api_url
        self.simulators: List[SSDSimulator] = []
        self.tasks: List[asyncio.Task] = []
    
    def add_drive(self, drive_id: str) -> SSDSimulator:
        """Add a new drive simulator"""
        simulator = SSDSimulator(drive_id, self.api_url)
        self.simulators.append(simulator)
        return simulator
    
    async def start_all_simulations(self, interval: float = 30.0) -> None:
        """Start all drive simulations"""
        for simulator in self.simulators:
            task = asyncio.create_task(simulator.start_simulation(interval))
            self.tasks.append(task)
        
        logger.info(f"Started {len(self.simulators)} drive simulations")
        
        # Wait for all tasks
        await asyncio.gather(*self.tasks)
    
    def stop_all_simulations(self) -> None:
        """Stop all drive simulations"""
        for simulator in self.simulators:
            simulator.stop_simulation()
        
        for task in self.tasks:
            task.cancel()
        
        logger.info("Stopped all drive simulations")


async def main():
    """Main simulation entry point"""
    # Create multi-drive simulator
    multi_sim = MultiDriveSimulator()
    
    # Add multiple drives
    for i in range(5):  # Simulate 5 drives
        drive_id = f"ssd_{i:03d}"
        multi_sim.add_drive(drive_id)
    
    try:
        # Start all simulations
        await multi_sim.start_all_simulations(interval=30.0)
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        multi_sim.stop_all_simulations()


if __name__ == "__main__":
    asyncio.run(main())
