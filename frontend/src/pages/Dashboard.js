import React from 'react';
import { useQuery } from 'react-query';
import { Link } from 'react-router-dom';
import { 
  CpuChipIcon, 
  ExclamationTriangleIcon, 
  CheckCircleIcon,
  XCircleIcon,
  ClockIcon
} from '@heroicons/react/24/outline';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, PieChart, Pie, Cell } from 'recharts';
import { api } from '../services/api';

const COLORS = ['#10B981', '#F59E0B', '#EF4444'];

function Dashboard() {
  const { data: drives, isLoading: drivesLoading } = useQuery(
    'drives',
    () => api.getDrives(),
    { refetchInterval: 30000 }
  );

  const { data: metrics, isLoading: metricsLoading } = useQuery(
    'metrics',
    () => api.getMetrics(),
    { refetchInterval: 10000 }
  );

  if (drivesLoading || metricsLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="spinner"></div>
      </div>
    );
  }

  const healthyCount = drives?.filter(d => d.health_score >= 80).length || 0;
  const degradingCount = drives?.filter(d => d.health_score >= 50 && d.health_score < 80).length || 0;
  const failingCount = drives?.filter(d => d.health_score < 50).length || 0;

  const healthData = [
    { name: 'Healthy', value: healthyCount, color: '#10B981' },
    { name: 'Degrading', value: degradingCount, color: '#F59E0B' },
    { name: 'Failing', value: failingCount, color: '#EF4444' },
  ];

  const performanceData = drives?.slice(0, 5).map(drive => ({
    name: drive.drive_id,
    iops_read: drive.iops_read,
    iops_write: drive.iops_write,
    health_score: drive.health_score,
  })) || [];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">SSD Health Dashboard</h1>
        <p className="mt-1 text-sm text-gray-500">
          Real-time monitoring of SSD health and performance
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <CheckCircleIcon className="h-8 w-8 text-green-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Healthy Drives</dt>
                  <dd className="metric-card-value">{healthyCount}</dd>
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
                  <dt className="metric-card-title">Degrading Drives</dt>
                  <dd className="metric-card-value">{degradingCount}</dd>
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
                  <dt className="metric-card-title">Failing Drives</dt>
                  <dd className="metric-card-value">{failingCount}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <ClockIcon className="h-8 w-8 text-blue-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Total Drives</dt>
                  <dd className="metric-card-value">{drives?.length || 0}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Health Distribution */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Drive Health Distribution</h3>
          <ResponsiveContainer width="100%" height={300}>
            <PieChart>
              <Pie
                data={healthData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, value }) => `${name}: ${value}`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {healthData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Performance Overview */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Performance Overview</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={performanceData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="iops_read" fill="#3B82F6" name="Read IOPS" />
              <Bar dataKey="iops_write" fill="#10B981" name="Write IOPS" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Drive List */}
      <div className="bg-white shadow overflow-hidden sm:rounded-md">
        <div className="px-4 py-5 sm:px-6">
          <h3 className="text-lg leading-6 font-medium text-gray-900">Drive Status</h3>
          <p className="mt-1 max-w-2xl text-sm text-gray-500">
            Current status of all monitored drives
          </p>
        </div>
        <ul className="divide-y divide-gray-200">
          {drives?.map((drive) => (
            <li key={drive.drive_id}>
              <Link
                to={`/drives/${drive.drive_id}`}
                className="block hover:bg-gray-50 px-4 py-4 sm:px-6"
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center">
                    <div className="flex-shrink-0">
                      <CpuChipIcon className="h-8 w-8 text-gray-400" />
                    </div>
                    <div className="ml-4">
                      <div className="flex items-center">
                        <p className="text-sm font-medium text-gray-900">
                          {drive.drive_id}
                        </p>
                        <span className={`ml-2 health-indicator ${
                          drive.health_score >= 80 ? 'health-healthy' :
                          drive.health_score >= 50 ? 'health-degrading' : 'health-failing'
                        }`}>
                          {drive.health_score >= 80 ? 'Healthy' :
                           drive.health_score >= 50 ? 'Degrading' : 'Failing'}
                        </span>
                      </div>
                      <div className="mt-1 text-sm text-gray-500">
                        Health Score: {drive.health_score.toFixed(1)}% | 
                        Temperature: {drive.temperature_c.toFixed(1)}°C | 
                        IOPS: {drive.iops_read.toFixed(0)}/{drive.iops_write.toFixed(0)}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center text-sm text-gray-500">
                    <span className="status-badge status-online">
                      Online
                    </span>
                  </div>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}

export default Dashboard;
