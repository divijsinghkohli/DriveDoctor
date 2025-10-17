import React from 'react';
import { useQuery } from 'react-query';
import { 
  ChartBarIcon,
  DocumentTextIcon,
  ClockIcon,
  CheckCircleIcon
} from '@heroicons/react/24/outline';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';
import { api } from '../services/api';

const COLORS = ['#10B981', '#F59E0B', '#EF4444', '#6B7280'];

function Reports() {
  const { data: report, isLoading: reportLoading } = useQuery(
    'batch-report',
    () => api.getBatchReport(),
    { refetchInterval: 60000 }
  );

  const { data: metrics, isLoading: metricsLoading } = useQuery(
    'metrics',
    () => api.getMetrics(),
    { refetchInterval: 30000 }
  );

  if (reportLoading || metricsLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="spinner"></div>
      </div>
    );
  }

  const healthData = [
    { name: 'Healthy', value: report?.healthy_drives || 0, color: '#10B981' },
    { name: 'Degrading', value: report?.degrading_drives || 0, color: '#F59E0B' },
    { name: 'Failing', value: report?.failing_drives || 0, color: '#EF4444' },
    { name: 'Offline', value: report?.offline_drives || 0, color: '#6B7280' },
  ];

  const performanceData = [
    { name: 'Read IOPS', value: metrics?.average_health_score || 0 },
    { name: 'Write IOPS', value: metrics?.total_telemetry_points || 0 },
    { name: 'Latency', value: metrics?.api_requests_per_second || 0 },
    { name: 'Temperature', value: metrics?.prediction_latency_ms || 0 },
  ];

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">System Reports</h1>
          <p className="mt-1 text-sm text-gray-500">
            Comprehensive analysis and performance reports
          </p>
        </div>
        <button
          onClick={() => api.triggerBatchTest()}
          className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        >
          <ChartBarIcon className="h-4 w-4 mr-2" />
          Generate Report
        </button>
      </div>

      {/* Report Summary */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <CheckCircleIcon className="h-8 w-8 text-green-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Total Drives</dt>
                  <dd className="metric-card-value">{report?.total_drives || 0}</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <ChartBarIcon className="h-8 w-8 text-blue-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Average Health</dt>
                  <dd className="metric-card-value">{report?.average_health_score?.toFixed(1) || 0}%</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <ClockIcon className="h-8 w-8 text-yellow-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Test Duration</dt>
                  <dd className="metric-card-value">{report?.test_duration_seconds || 0}s</dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="metric-card">
          <div className="metric-card-header">
            <div className="flex items-center">
              <div className="flex-shrink-0">
                <DocumentTextIcon className="h-8 w-8 text-purple-500" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="metric-card-title">Accuracy</dt>
                  <dd className="metric-card-value">{report?.predictions_accuracy?.toFixed(1) || 0}%</dd>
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

        {/* Performance Metrics */}
        <div className="chart-container">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Performance Metrics</h3>
          <ResponsiveContainer width="100%" height={300}>
            <BarChart data={performanceData}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="name" />
              <YAxis />
              <Tooltip />
              <Bar dataKey="value" fill="#3B82F6" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recommendations */}
      {report?.recommendations && report.recommendations.length > 0 && (
        <div className="bg-white shadow overflow-hidden sm:rounded-md">
          <div className="px-4 py-5 sm:px-6">
            <h3 className="text-lg leading-6 font-medium text-gray-900">Recommendations</h3>
            <p className="mt-1 max-w-2xl text-sm text-gray-500">
              System recommendations based on current analysis
            </p>
          </div>
          <ul className="divide-y divide-gray-200">
            {report.recommendations.map((recommendation, index) => (
              <li key={index} className="px-4 py-4 sm:px-6">
                <div className="flex items-center">
                  <div className="flex-shrink-0">
                    <CheckCircleIcon className="h-5 w-5 text-blue-500" />
                  </div>
                  <div className="ml-3">
                    <p className="text-sm text-gray-900">{recommendation}</p>
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* System Metrics */}
      <div className="bg-white shadow overflow-hidden sm:rounded-md">
        <div className="px-4 py-5 sm:px-6">
          <h3 className="text-lg leading-6 font-medium text-gray-900">System Metrics</h3>
          <p className="mt-1 max-w-2xl text-sm text-gray-500">
            Current system performance and resource utilization
          </p>
        </div>
        <dl className="grid grid-cols-1 gap-x-4 gap-y-6 sm:grid-cols-2 lg:grid-cols-3">
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">API Requests/sec</dt>
            <dd className="mt-1 text-sm text-gray-900">{metrics?.api_requests_per_second?.toFixed(1) || 0}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Prediction Latency</dt>
            <dd className="mt-1 text-sm text-gray-900">{metrics?.prediction_latency_ms?.toFixed(1) || 0}ms</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Database Connections</dt>
            <dd className="mt-1 text-sm text-gray-900">{metrics?.database_connections || 0}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Redis Connections</dt>
            <dd className="mt-1 text-sm text-gray-900">{metrics?.redis_connections || 0}</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">Memory Usage</dt>
            <dd className="mt-1 text-sm text-gray-900">{metrics?.memory_usage_mb?.toFixed(1) || 0} MB</dd>
          </div>
          <div className="sm:col-span-1">
            <dt className="text-sm font-medium text-gray-500">CPU Usage</dt>
            <dd className="mt-1 text-sm text-gray-900">{metrics?.cpu_usage_percent?.toFixed(1) || 0}%</dd>
          </div>
        </dl>
      </div>
    </div>
  );
}

export default Reports;
