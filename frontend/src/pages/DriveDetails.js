import React from 'react';
import { useParams } from 'react-router-dom';
import { useQuery } from 'react-query';
import { 
  CpuChipIcon, 
  ExclamationTriangleIcon,
  CheckCircleIcon,
  XCircleIcon
} from '@heroicons/react/24/outline';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';
import { api } from '../services/api';

function DriveDetails() {
  const { driveId } = useParams();
  
  const { data: drive, isLoading: driveLoading } = useQuery(
    ['drive', driveId],
    () => api.getDrive(driveId),
    { refetchInterval: 30000 }
  );

  const { data: telemetry, isLoading: telemetryLoading } = useQuery(
    ['telemetry', driveId],
    () => api.getDriveTelemetry(driveId, 100, 24),
    { refetchInterval: 10000 }
  );

  if (driveLoading || telemetryLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="spinner"></div>
      </div>
    );
  }

  if (!drive) {
    return (
      <div className="text-center py-12">
        <XCircleIcon className="mx-auto h-12 w-12 text-gray-400" />
        <h3 className="mt-2 text-sm font-medium text-gray-900">Drive not found</h3>
        <p className="mt-1 text-sm text-gray-500">
          The drive {driveId} could not be found.
        </p>
      </div>
    );
  }

  const healthStatus = drive.health_score >= 80 ? 'healthy' : 
                      drive.health_score >= 50 ? 'degrading' : 'failing';

  const chartData = telemetry?.telemetry?.slice(0, 50).map(point => ({
    time: new Date(point.timestamp * 1000).toLocaleTimeString(),
    health_score: point.health_score,
    temperature: point.temperature_c,
    iops_read: point.iops_read,
    iops_write: point.iops_write,
    latency_read: point.latency_read_us,
    latency_write: point.latency_write_us
  })) || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">{drive.drive_id}</h1>
          <p className="mt-1 text-sm text-gray-500">
            Last seen: {new Date(drive.last_seen * 1000).toLocaleString()}
          </p>
        </div>
        <div className="flex items-center space-x-4">
          <span className={`health-indicator ${
            healthStatus === 'healthy' ? 'health-healthy' :
            healthStatus === 'degrading' ? 'health-degrading' : 'health-failing'
          }`}>
            {healthStatus === 'healthy' ? 'Healthy' :
             healthStatus === 'degrading' ? 'Degrading' : 'Failing'}
          </span>
          <span className="status-badge status-online">
            Online
          </span>
        </div>
      </div>

      {/* Metrics Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <CheckCircleIcon className="h-8 w-8 text-green-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Health Score</dt>
                  <dd className="metric-card-value">{drive.health_score.toFixed(1)}%</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <CpuChipIcon className="h-8 w-8 text-blue-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Temperature</dt>
                  <dd className="metric-card-value">{drive.temperature_c.toFixed(1)}°C</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <ExclamationTriangleIcon className="h-8 w-8 text-yellow-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Errors</dt>
                  <dd className="metric-card-value">{drive.error_count}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <XCircleIcon className="h-8 w-8 text-red-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Bad Blocks</dt>
                  <dd className="metric-card-value">{drive.bad_blocks}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Health Score Trend */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Health Score Trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis domain={[0, 100]} />
              <Tooltip />
              <Line type="monotone" dataKey="health_score" stroke="#10B981" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Temperature Trend */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Temperature Trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="temperature" stroke="#EF4444" strokeWidth={2} />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* IOPS Performance */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">IOPS Performance</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="iops_read" stroke="#3B82F6" strokeWidth={2} name="Read IOPS" />
              <Line type="monotone" dataKey="iops_write" stroke="#10B981" strokeWidth={2} name="Write IOPS" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        {/* Latency Trend */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Latency Trend</h3>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="time" />
              <YAxis />
              <Tooltip />
              <Line type="monotone" dataKey="latency_read" stroke="#8B5CF6" strokeWidth={2} name="Read Latency (μs)" />
              <Line type="monotone" dataKey="latency_write" stroke="#F59E0B" strokeWidth={2} name="Write Latency (μs)" />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Drive Information */}
      <div className="bg-white shadow overflow-hidden sm:rounded-md">
        <div className="px-4 py-5 sm:px-6">
          <h3 className="text-lg leading-6 font-medium text-gray-900">Drive Information</h3>
        </div>
        <dl className="grid grid-cols-1 gap-x-4 gap-y-6 sm:grid-cols-2">
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Drive ID</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.drive_id}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Health Score</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.health_score.toFixed(1)}%</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Read IOPS</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.iops_read.toFixed(0)}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Write IOPS</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.iops_write.toFixed(0)}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Temperature</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.temperature_c.toFixed(1)}°C</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Wear Leveling</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.wear_leveling_pct.toFixed(1)}%</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Error Count</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.error_count}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Bad Blocks</dt>
            <dd className="mt-1 text-sm text-gray-900">{drive.bad_blocks}</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}

export default DriveDetails;
