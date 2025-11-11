import { useQuery } from '@tanstack/react-query';
import { HardDrive, Network, Activity, TrendingUp, AlertCircle, CheckCircle } from 'lucide-react';
import { deviceAPI, topologyAPI } from '../services/api';
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from 'recharts';

export default function Dashboard() {
  const { data: devicesData, isLoading: devicesLoading } = useQuery({
    queryKey: ['devices'],
    queryFn: deviceAPI.getAll,
  });

  const { data: topologyData, isLoading: topologyLoading } = useQuery({
    queryKey: ['topology'],
    queryFn: topologyAPI.get,
  });

  const devices = devicesData?.devices || [];
  const totalDevices = devicesData?.total || 0;
  const totalConnections = topologyData?.metadata?.total_connections || 0;

  // Calculate device statistics
  const devicesByType = devices.reduce((acc: any, device) => {
    acc[device.device_type] = (acc[device.device_type] || 0) + 1;
    return acc;
  }, {});

  const devicesByStatus = devices.reduce((acc: any, device) => {
    acc[device.status] = (acc[device.status] || 0) + 1;
    return acc;
  }, {});

  const deviceTypeData = Object.entries(devicesByType).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    value,
  }));

  const deviceStatusData = Object.entries(devicesByStatus).map(([name, value]) => ({
    name: name.charAt(0).toUpperCase() + name.slice(1),
    value,
  }));

  const COLORS = ['#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'];

  const StatCard = ({ title, value, icon: Icon, color, description, loading }: any) => (
    <div className="bg-white rounded-lg shadow-md p-6 border-l-4" style={{ borderLeftColor: color }}>
      <div className="flex items-center justify-between">
        <div className="flex-1">
          <p className="text-sm font-medium text-gray-500 mb-1">{title}</p>
          {loading ? (
            <div className="h-8 bg-gray-200 rounded animate-pulse w-20"></div>
          ) : (
            <p className="text-3xl font-bold text-gray-800">{value}</p>
          )}
          <p className="text-xs text-gray-400 mt-2">{description}</p>
        </div>
        <div className="p-3 rounded-full" style={{ backgroundColor: `${color}15` }}>
          <Icon className="w-8 h-8" style={{ color }} />
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-blue-600 to-blue-800 rounded-lg shadow-lg p-6 text-white">
        <h2 className="text-2xl font-bold mb-2">Welcome to Network Topology Explorer! 👋</h2>
        <p className="text-blue-100">
          Monitor your ISP network infrastructure in real-time. Click on any section to explore devices, 
          view topology, or manage connections.
        </p>
      </div>

      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <StatCard
          title="Total Devices"
          value={totalDevices}
          icon={HardDrive}
          color="#3B82F6"
          description="Network devices registered"
          loading={devicesLoading}
        />
        <StatCard
          title="Connections"
          value={totalConnections}
          icon={Network}
          color="#10B981"
          description="Active network connections"
          loading={topologyLoading}
        />
        <StatCard
          title="Online Devices"
          value={devicesByStatus.active || 0}
          icon={CheckCircle}
          color="#10B981"
          description="Currently responding devices"
          loading={devicesLoading}
        />
        <StatCard
          title="Issues Detected"
          value={devicesByStatus.error || 0}
          icon={AlertCircle}
          color="#EF4444"
          description="Devices needing attention"
          loading={devicesLoading}
        />
      </div>

      {/* Charts Section */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Device Types Chart */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-800">Devices by Type</h3>
            <Activity className="w-5 h-5 text-gray-400" />
          </div>
          {devicesLoading ? (
            <div className="h-64 flex items-center justify-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
            </div>
          ) : deviceTypeData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={deviceTypeData}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="name" />
                <YAxis />
                <Tooltip />
                <Bar dataKey="value" fill="#3B82F6" />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400">
              <div className="text-center">
                <HardDrive className="w-12 h-12 mx-auto mb-2 opacity-50" />
                <p>No devices yet</p>
                <p className="text-sm">Add devices to see statistics</p>
              </div>
            </div>
          )}
        </div>

        {/* Device Status Chart */}
        <div className="bg-white rounded-lg shadow-md p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold text-gray-800">Device Status</h3>
            <TrendingUp className="w-5 h-5 text-gray-400" />
          </div>
          {devicesLoading ? (
            <div className="h-64 flex items-center justify-center">
              <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
            </div>
          ) : deviceStatusData.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={deviceStatusData}
                  cx="50%"
                  cy="50%"
                  labelLine={false}
                  label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                  outerRadius={80}
                  fill="#8884d8"
                  dataKey="value"
                >
                  {deviceStatusData.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-64 flex items-center justify-center text-gray-400">
              <div className="text-center">
                <Activity className="w-12 h-12 mx-auto mb-2 opacity-50" />
                <p>No status data</p>
                <p className="text-sm">Device status will appear here</p>
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Quick Actions */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <h3 className="text-lg font-semibold text-gray-800 mb-4">Quick Actions</h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <a
            href="/devices"
            className="p-4 border-2 border-gray-200 rounded-lg hover:border-blue-500 hover:bg-blue-50 transition-all group"
          >
            <HardDrive className="w-8 h-8 text-blue-600 mb-2 group-hover:scale-110 transition-transform" />
            <h4 className="font-semibold text-gray-800 mb-1">Add New Device</h4>
            <p className="text-sm text-gray-500">Register a router, switch, or other network equipment</p>
          </a>
          <a
            href="/topology"
            className="p-4 border-2 border-gray-200 rounded-lg hover:border-green-500 hover:bg-green-50 transition-all group"
          >
            <Network className="w-8 h-8 text-green-600 mb-2 group-hover:scale-110 transition-transform" />
            <h4 className="font-semibold text-gray-800 mb-1">View Topology</h4>
            <p className="text-sm text-gray-500">See your network's visual map with all connections</p>
          </a>
          <a
            href="/settings"
            className="p-4 border-2 border-gray-200 rounded-lg hover:border-purple-500 hover:bg-purple-50 transition-all group"
          >
            <Activity className="w-8 h-8 text-purple-600 mb-2 group-hover:scale-110 transition-transform" />
            <h4 className="font-semibold text-gray-800 mb-1">System Settings</h4>
            <p className="text-sm text-gray-500">Configure discovery, credentials, and preferences</p>
          </a>
        </div>
      </div>

      {/* Help Tip */}
      <div className="bg-blue-50 border-l-4 border-blue-500 p-4 rounded">
        <div className="flex items-start">
          <div className="flex-shrink-0">
            <svg className="h-5 w-5 text-blue-500" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
            </svg>
          </div>
          <div className="ml-3">
            <p className="text-sm text-blue-700">
              <strong>New to the system?</strong> Click the "Help & Tips" button in the sidebar to learn how to use each feature. 
              All buttons have helpful tooltips when you hover over them!
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
