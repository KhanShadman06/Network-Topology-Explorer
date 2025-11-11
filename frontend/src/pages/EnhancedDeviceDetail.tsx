import { useState, useEffect } from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  ArrowLeft,
  Router,
  Activity,
  Network,
  Terminal as TerminalIcon,
  TrendingUp,
  AlertTriangle,
  ChevronRight,
  RefreshCw,
  Zap,
  HardDrive,
  Server
} from 'lucide-react';
import { deviceAPI, topologyAPI, flowAPI } from '../services/api';

interface ConnectedDevice {
  id: string;
  hostname: string;
  ip_address: string;
  device_type: string;
  status: string;
  direction: 'upstream' | 'downstream' | 'peer';
}

interface InterfaceStats {
  name: string;
  status: string;
  bandwidth_in: number;
  bandwidth_out: number;
  packets_in: number;
  packets_out: number;
  errors: number;
}

export default function EnhancedDeviceDetail() {
  const { deviceId } = useParams<{ deviceId: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<'overview' | 'connections' | 'traffic' | 'terminal'>('overview');
  const [navigationPath, setNavigationPath] = useState<Array<{ id: string; name: string }>>([]);
  const [terminalCommand, setTerminalCommand] = useState('');
  const [terminalOutput, setTerminalOutput] = useState<string[]>([]);

  // Fetch device details
  const { data: device, isLoading: deviceLoading, error: deviceError } = useQuery({
    queryKey: ['device', deviceId],
    queryFn: async () => {
      const response = await fetch(`http://localhost:8000/api/v1/devices/${deviceId}`);
      if (!response.ok) {
        throw new Error(`Failed to fetch device: ${response.statusText}`);
      }
      return response.json();
    },
    enabled: !!deviceId,
    retry: 1,
  });

  // Fetch topology to get connections
  const { data: topology } = useQuery({
    queryKey: ['topology'],
    queryFn: topologyAPI.get
  });

  // Fetch connected devices
  const connectedDevices: ConnectedDevice[] = topology?.connections
    ?.filter((conn: any) => 
      conn.source_device_id === deviceId || conn.target_device_id === deviceId
    )
    .map((conn: any) => {
      const isSource = conn.source_device_id === deviceId;
      const connectedDeviceId = isSource ? conn.target_device_id : conn.source_device_id;
      const connectedDevice = topology.devices.find((d: any) => d.id === connectedDeviceId);
      
      // Determine direction based on device types
      let direction: 'upstream' | 'downstream' | 'peer' = 'peer';
      if (device && connectedDevice) {
        if (device.device_type === 'router' && connectedDevice.device_type === 'switch') {
          direction = 'downstream';
        } else if (device.device_type === 'switch' && connectedDevice.device_type === 'router') {
          direction = 'upstream';
        } else if (device.device_type === connectedDevice.device_type) {
          direction = 'peer';
        }
      }

      return connectedDevice ? {
        id: connectedDevice.id,
        hostname: connectedDevice.hostname,
        ip_address: connectedDevice.ip_address,
        device_type: connectedDevice.device_type,
        status: connectedDevice.status,
        direction
      } : null;
    })
    .filter(Boolean) || [];

  // Fetch real-time interface statistics with auto-refresh
  const { data: interfaceData, isLoading: interfaceLoading } = useQuery({
    queryKey: ['interfaces', deviceId],
    queryFn: async () => {
      const response = await fetch(`http://localhost:8000/api/v1/device-connection/${deviceId}/interfaces`);
      const data = await response.json();
      return data;
    },
    enabled: !!deviceId,
    refetchInterval: 30000, // Refresh every 30 seconds
    staleTime: 25000 // Consider data stale after 25 seconds
  });

  // Parse interface stats from API response
  const interfaceStats: InterfaceStats[] = interfaceData?.parsed_interfaces?.map((iface: any) => ({
    name: iface.name || 'Unknown',
    status: iface.status || 'unknown',
    bandwidth_in: parseFloat(iface.bandwidth_in) || 0,
    bandwidth_out: parseFloat(iface.bandwidth_out) || 0,
    packets_in: parseInt(iface.packets_in) || 0,
    packets_out: parseInt(iface.packets_out) || 0,
    errors: parseInt(iface.errors) || 0
  })) || [];

  // Fetch real-time metrics from new metrics API
  const { data: metricsData } = useQuery({
    queryKey: ['metrics-realtime', deviceId],
    queryFn: async () => {
      const response = await fetch(`http://localhost:8000/api/v1/metrics/${deviceId}/realtime`);
      return response.json();
    },
    enabled: !!deviceId,
    refetchInterval: 30000 // Refresh every 30 seconds
  });

  // Fetch flow statistics for this device
  const { data: flowData } = useQuery({
    queryKey: ['device-flows', device?.ip_address],
    queryFn: () => flowAPI.getDeviceStats(device!.ip_address, 24),
    enabled: !!device?.ip_address,
    refetchInterval: 30000 // Refresh every 30 seconds
  });

  const handleDeviceNavigation = (targetDevice: ConnectedDevice) => {
    // Add current device to navigation path
    if (device) {
      setNavigationPath([...navigationPath, { id: device.id, name: device.hostname }]);
    }
    navigate(`/devices/${targetDevice.id}`);
  };

  const handleTerminalCommand = async () => {
    if (!terminalCommand.trim()) return;

    setTerminalOutput([...terminalOutput, `$ ${terminalCommand}`, '> Executing command...']);
    
    // In production, call the SSH execution API
    // const result = await deviceConnectionAPI.executeCommands(deviceId, [terminalCommand]);
    
    // Mock response
    setTimeout(() => {
      setTerminalOutput(prev => [...prev, 
        'Command executed successfully.',
        'Output: [Sample output for demonstration]',
        ''
      ]);
    }, 500);
    
    setTerminalCommand('');
  };

  const formatBytes = (bytes: number): string => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
  };

  const formatBandwidth = (bytes: number, hours: number): string => {
    if (!bytes || !hours) return '0 Mbps';
    const seconds = hours * 3600;
    const bitsPerSecond = (bytes * 8) / seconds;
    const mbps = bitsPerSecond / 1_000_000;
    return `${mbps.toFixed(2)} Mbps`;
  };

  const getDeviceIcon = (type: string) => {
    switch (type) {
      case 'router': return Router;
      case 'switch': return HardDrive;
      case 'firewall': return AlertTriangle;
      case 'server': return Server;
      default: return Network;
    }
  };

  const getDirectionIcon = (direction: string) => {
    if (direction === 'upstream') return '⬆️';
    if (direction === 'downstream') return '⬇️';
    return '↔️';
  };

  if (deviceLoading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  if (deviceError) {
    return (
      <div className="text-center py-12">
        <h2 className="text-2xl font-bold text-red-600 mb-2">Error Loading Device</h2>
        <p className="text-gray-600">{(deviceError as Error).message}</p>
        <button
          onClick={() => navigate('/devices')}
          className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Back to Devices
        </button>
      </div>
    );
  }

  if (!device) {
    return (
      <div className="text-center py-12">
        <h2 className="text-2xl font-bold text-gray-900 mb-2">Device Not Found</h2>
        <p className="text-gray-600">The device with ID {deviceId} could not be found.</p>
        <button
          onClick={() => navigate('/devices')}
          className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Back to Devices
        </button>
      </div>
    );
  }

  const DeviceIcon = getDeviceIcon(device.device_type);

  return (
    <div className="space-y-6">
      {/* Header with Breadcrumb Navigation */}
      <div className="bg-white shadow rounded-lg p-6">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-3">
            <button
              onClick={() => navigate(-1)}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <ArrowLeft className="w-5 h-5 text-gray-600" />
            </button>
            
            {/* Breadcrumb */}
            <div className="flex items-center space-x-2 text-sm text-gray-600">
              <Link to="/devices" className="hover:text-blue-600">Devices</Link>
              {navigationPath.map((item, index) => (
                <div key={item.id} className="flex items-center space-x-2">
                  <ChevronRight className="w-4 h-4" />
                  <button
                    onClick={() => navigate(`/devices/${item.id}`)}
                    className="hover:text-blue-600"
                  >
                    {item.name}
                  </button>
                </div>
              ))}
              <ChevronRight className="w-4 h-4" />
              <span className="text-gray-900 font-medium">{device.hostname}</span>
            </div>
          </div>
          
          <button className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700">
            <RefreshCw className="w-4 h-4" />
            <span>Refresh Data</span>
          </button>
        </div>

        {/* Device Header */}
        <div className="flex items-start space-x-4">
          <div className="p-3 bg-blue-100 rounded-lg">
            <DeviceIcon className="w-8 h-8 text-blue-600" />
          </div>
          <div className="flex-1">
            <h1 className="text-2xl font-bold text-gray-900">{device.hostname}</h1>
            <p className="text-gray-600">{device.ip_address}</p>
            <div className="flex items-center space-x-4 mt-2">
              <span className="px-3 py-1 bg-green-100 text-green-800 rounded-full text-sm font-medium">
                {device.status || 'unknown'}
              </span>
              <span className="text-sm text-gray-600">{device.vendor} {device.model}</span>
              <span className="text-sm text-gray-600">{device.location}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div className="bg-white shadow rounded-lg">
        <div className="border-b border-gray-200">
          <nav className="flex space-x-8 px-6">
            {[
              { id: 'overview', label: 'Overview', icon: Activity },
              { id: 'connections', label: 'Connected Devices', icon: Network },
              { id: 'traffic', label: 'Traffic Monitor', icon: TrendingUp },
              { id: 'terminal', label: 'Terminal', icon: TerminalIcon }
            ].map(tab => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id as any)}
                  className={`flex items-center space-x-2 py-4 px-2 border-b-2 font-medium text-sm transition-colors ${
                    activeTab === tab.id
                      ? 'border-blue-500 text-blue-600'
                      : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        <div className="p-6">
          {/* Overview Tab */}
          {activeTab === 'overview' && (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              <div className="bg-gradient-to-br from-blue-50 to-blue-100 p-6 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-sm font-medium text-blue-900">CPU Usage</h3>
                  <Zap className="w-5 h-5 text-blue-600" />
                </div>
                <p className="text-3xl font-bold text-blue-900">
                  {metricsData?.metrics?.find((m: any) => m.metric_type === 'cpu')?.value?.toFixed(1) || '--'}%
                </p>
                <div className="mt-2 bg-blue-200 rounded-full h-2">
                  <div 
                    className="bg-blue-600 h-2 rounded-full transition-all" 
                    style={{ width: `${metricsData?.metrics?.find((m: any) => m.metric_type === 'cpu')?.value || 0}%` }}
                  ></div>
                </div>
                <p className="text-xs text-blue-700 mt-1">
                  {metricsData?.metrics?.find((m: any) => m.metric_type === 'cpu')?.age_seconds 
                    ? `Updated ${Math.round(metricsData.metrics.find((m: any) => m.metric_type === 'cpu').age_seconds)}s ago`
                    : 'No data'}
                </p>
              </div>

              <div className="bg-gradient-to-br from-green-50 to-green-100 p-6 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-sm font-medium text-green-900">Memory Usage</h3>
                  <HardDrive className="w-5 h-5 text-green-600" />
                </div>
                <p className="text-3xl font-bold text-green-900">
                  {metricsData?.metrics?.find((m: any) => m.metric_type === 'memory')?.value?.toFixed(1) || '--'}%
                </p>
                <div className="mt-2 bg-green-200 rounded-full h-2">
                  <div 
                    className="bg-green-600 h-2 rounded-full transition-all" 
                    style={{ width: `${metricsData?.metrics?.find((m: any) => m.metric_type === 'memory')?.value || 0}%` }}
                  ></div>
                </div>
                <p className="text-xs text-green-700 mt-1">
                  {metricsData?.metrics?.find((m: any) => m.metric_type === 'memory')?.age_seconds 
                    ? `Updated ${Math.round(metricsData.metrics.find((m: any) => m.metric_type === 'memory').age_seconds)}s ago`
                    : 'No data'}
                </p>
              </div>

              <div className="bg-gradient-to-br from-purple-50 to-purple-100 p-6 rounded-lg">
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-sm font-medium text-purple-900">Uptime</h3>
                  <Activity className="w-5 h-5 text-purple-600" />
                </div>
                <p className="text-3xl font-bold text-purple-900">
                  {(() => {
                    const uptime = metricsData?.metrics?.find((m: any) => m.metric_type === 'uptime')?.value;
                    if (!uptime) return '--';
                    const days = Math.floor(uptime / 100 / 86400);
                    return `${days}d`;
                  })()}
                </p>
                <p className="text-sm text-purple-700 mt-1">Since: Oct 24, 2025</p>
              </div>

              <div className="bg-white border-2 border-gray-200 p-6 rounded-lg col-span-full">
                <h3 className="text-lg font-semibold text-gray-900 mb-4">Quick Stats</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <p className="text-sm text-gray-600">Total Interfaces</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {metricsData?.metrics?.find((m: any) => m.metric_type === 'interface_count')?.value || interfaceStats.length || '--'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600">Active Interfaces</p>
                    <p className="text-2xl font-bold text-green-600">
                      {interfaceStats.filter(i => i.status === 'up').length || '--'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600">Total Bandwidth In</p>
                    <p className="text-2xl font-bold text-gray-900">
                      {interfaceStats.length > 0 
                        ? `${interfaceStats.reduce((sum, i) => sum + i.bandwidth_in, 0).toFixed(0)} Mbps`
                        : '--'}
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-gray-600">Total Errors</p>
                    <p className="text-2xl font-bold text-yellow-600">
                      {interfaceStats.length > 0 
                        ? interfaceStats.reduce((sum, i) => sum + i.errors, 0)
                        : '--'}
                    </p>
                  </div>
                </div>
              </div>

              {/* Flow Statistics */}
              {flowData && (
                <div className="bg-gradient-to-br from-indigo-50 to-indigo-100 border-2 border-indigo-200 p-6 rounded-lg col-span-full">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-semibold text-indigo-900">NetFlow Traffic Analysis (24h)</h3>
                    <TrendingUp className="w-5 h-5 text-indigo-600" />
                  </div>
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg">
                      <p className="text-sm text-indigo-700 mb-1">Traffic Sent</p>
                      <p className="text-2xl font-bold text-indigo-900">
                        {formatBytes(flowData.total_traffic?.sent_bytes || 0)}
                      </p>
                      <p className="text-xs text-indigo-600 mt-1">
                        {(flowData.total_traffic?.sent_packets || 0).toLocaleString()} packets
                      </p>
                    </div>
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg">
                      <p className="text-sm text-indigo-700 mb-1">Traffic Received</p>
                      <p className="text-2xl font-bold text-indigo-900">
                        {formatBytes(flowData.total_traffic?.received_bytes || 0)}
                      </p>
                      <p className="text-xs text-indigo-600 mt-1">
                        {(flowData.total_traffic?.received_packets || 0).toLocaleString()} packets
                      </p>
                    </div>
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg">
                      <p className="text-sm text-indigo-700 mb-1">Total Traffic</p>
                      <p className="text-2xl font-bold text-indigo-900">
                        {formatBytes(flowData.total_traffic?.total_bytes || 0)}
                      </p>
                      <p className="text-xs text-indigo-600 mt-1">
                        Avg: {formatBandwidth(flowData.total_traffic?.total_bytes || 0, 24)}
                      </p>
                    </div>
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg">
                      <p className="text-sm text-indigo-700 mb-1">Total Packets</p>
                      <p className="text-2xl font-bold text-indigo-900">
                        {(flowData.total_traffic?.total_packets || 0).toLocaleString()}
                      </p>
                      <p className="text-xs text-indigo-600 mt-1">
                        Sent/Received
                      </p>
                    </div>
                  </div>

                  {/* Top Protocols */}
                  {flowData.protocols && flowData.protocols.length > 0 && (
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg mb-4">
                      <h4 className="text-sm font-semibold text-indigo-900 mb-3">Top Protocols</h4>
                      <div className="space-y-2">
                        {flowData.protocols.slice(0, 5).map((proto: any) => (
                          <div key={proto.protocol} className="flex items-center justify-between">
                            <div className="flex items-center space-x-2 flex-1">
                              <span className="text-sm font-medium text-indigo-900 w-16">{proto.protocol}</span>
                              <div className="flex-1 bg-indigo-200 rounded-full h-2">
                                <div 
                                  className="bg-indigo-600 h-2 rounded-full transition-all" 
                                  style={{ width: `${proto.percentage}%` }}
                                />
                              </div>
                              <span className="text-xs text-indigo-700 w-12 text-right">{proto.percentage.toFixed(1)}%</span>
                            </div>
                            <span className="text-xs text-indigo-600 ml-4">{formatBytes(proto.bytes)}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Top Conversations */}
                  {flowData.top_conversations && flowData.top_conversations.length > 0 && (
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg">
                      <h4 className="text-sm font-semibold text-indigo-900 mb-3">Top Conversations</h4>
                      <div className="space-y-2">
                        {flowData.top_conversations.slice(0, 5).map((conv: any, idx: number) => (
                          <div key={idx} className="flex items-center justify-between text-xs">
                            <div className="flex items-center space-x-2">
                              <span className="font-mono text-indigo-900">{conv.peer_ip}</span>
                              <span className="text-indigo-600">
                                {conv.direction === 'src' ? '→' : '←'}
                              </span>
                            </div>
                            <div className="flex items-center space-x-3">
                              <span className="text-indigo-700">{formatBytes(conv.bytes)}</span>
                              <span className="text-indigo-600">{conv.packets.toLocaleString()} pkts</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {(!flowData.protocols || flowData.protocols.length === 0) && (
                    <div className="bg-white bg-opacity-60 p-4 rounded-lg text-center">
                      <p className="text-sm text-indigo-700">No flow data available for this device in the last 24 hours</p>
                      <p className="text-xs text-indigo-600 mt-1">
                        Flow data is collected when the device exports NetFlow/sFlow to the collector
                      </p>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* Connected Devices Tab */}
          {activeTab === 'connections' && (
            <div>
              <div className="mb-6">
                <h2 className="text-xl font-bold text-gray-900 mb-2">Connected Devices</h2>
                <p className="text-gray-600">
                  Click on any device to navigate to it. {connectedDevices.length} device(s) connected.
                </p>
              </div>

              {connectedDevices.length === 0 ? (
                <div className="text-center py-12 bg-gray-50 rounded-lg">
                  <Network className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                  <p className="text-gray-600">No connected devices found</p>
                </div>
              ) : (
                <div className="grid gap-4">
                  {connectedDevices.map(connectedDevice => {
                    const ConnectedIcon = getDeviceIcon(connectedDevice.device_type);
                    return (
                      <button
                        key={connectedDevice.id}
                        onClick={() => handleDeviceNavigation(connectedDevice)}
                        className="flex items-center justify-between p-4 bg-white border-2 border-gray-200 rounded-lg hover:border-blue-500 hover:shadow-md transition-all group"
                      >
                        <div className="flex items-center space-x-4">
                          <div className="p-3 bg-gray-100 rounded-lg group-hover:bg-blue-100 transition-colors">
                            <ConnectedIcon className="w-6 h-6 text-gray-600 group-hover:text-blue-600" />
                          </div>
                          <div className="text-left">
                            <div className="flex items-center space-x-2">
                              <span className="text-lg font-semibold text-gray-900">{connectedDevice.hostname}</span>
                              <span className="text-xl">{getDirectionIcon(connectedDevice.direction)}</span>
                              <span className="text-xs px-2 py-1 bg-gray-100 rounded-full text-gray-600">
                                {connectedDevice.direction}
                              </span>
                            </div>
                            <p className="text-sm text-gray-600">{connectedDevice.ip_address}</p>
                            <p className="text-xs text-gray-500 capitalize">{connectedDevice.device_type}</p>
                          </div>
                        </div>
                        <div className="flex items-center space-x-3">
                          <span className={`px-3 py-1 rounded-full text-xs font-medium ${
                            connectedDevice.status === 'online' || connectedDevice.status === 'unknown'
                              ? 'bg-green-100 text-green-800'
                              : 'bg-red-100 text-red-800'
                          }`}>
                            {connectedDevice.status || 'unknown'}
                          </span>
                          <ChevronRight className="w-5 h-5 text-gray-400 group-hover:text-blue-600 group-hover:translate-x-1 transition-all" />
                        </div>
                      </button>
                    );
                  })}
                </div>
              )}
            </div>
          )}

          {/* Traffic Monitor Tab */}
          {activeTab === 'traffic' && (
            <div>
              <div className="flex items-center justify-between mb-6">
                <h2 className="text-xl font-bold text-gray-900">Interface Traffic</h2>
                <button
                  onClick={() => window.location.reload()}
                  className="flex items-center space-x-2 px-3 py-2 text-sm text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
                >
                  <RefreshCw className="w-4 h-4" />
                  <span>Refresh</span>
                </button>
              </div>

              {interfaceLoading ? (
                <div className="text-center py-12">
                  <RefreshCw className="w-8 h-8 text-gray-400 mx-auto mb-2 animate-spin" />
                  <p className="text-gray-600">Loading interface data...</p>
                </div>
              ) : interfaceStats.length === 0 ? (
                <div className="text-center py-12 bg-gray-50 rounded-lg">
                  <Network className="w-12 h-12 text-gray-400 mx-auto mb-3" />
                  <p className="text-gray-600">No interface data available</p>
                  <p className="text-sm text-gray-500 mt-2">Make sure the device is online and accessible</p>
                </div>
              ) : (
                <div className="space-y-4">
                  <div className="text-sm text-gray-600 mb-4">
                    Auto-refreshing every 30 seconds • Last updated: {new Date().toLocaleTimeString()}
                  </div>
                  {interfaceStats.map(iface => (
                  <div key={iface.name} className="bg-gray-50 p-4 rounded-lg">
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center space-x-3">
                        <h3 className="font-semibold text-gray-900">{iface.name}</h3>
                        <span className={`px-2 py-1 rounded-full text-xs font-medium ${
                          iface.status === 'up' ? 'bg-green-100 text-green-800' : 'bg-gray-300 text-gray-700'
                        }`}>
                          {iface.status}
                        </span>
                      </div>
                      {iface.errors > 0 && (
                        <span className="flex items-center space-x-1 text-red-600 text-sm">
                          <AlertTriangle className="w-4 h-4" />
                          <span>{iface.errors} errors</span>
                        </span>
                      )}
                    </div>

                    <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                      <div>
                        <p className="text-gray-600 mb-1">Bandwidth In</p>
                        <p className="text-lg font-semibold text-green-600">{iface.bandwidth_in} Mbps</p>
                        <div className="mt-1 bg-gray-200 rounded-full h-2">
                          <div className="bg-green-500 h-2 rounded-full" style={{ width: `${Math.min(iface.bandwidth_in / 10, 100)}%` }}></div>
                        </div>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">Bandwidth Out</p>
                        <p className="text-lg font-semibold text-blue-600">{iface.bandwidth_out} Mbps</p>
                        <div className="mt-1 bg-gray-200 rounded-full h-2">
                          <div className="bg-blue-500 h-2 rounded-full" style={{ width: `${Math.min(iface.bandwidth_out / 10, 100)}%` }}></div>
                        </div>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">Packets In</p>
                        <p className="text-lg font-semibold text-gray-900">{iface.packets_in.toLocaleString()}</p>
                      </div>
                      <div>
                        <p className="text-gray-600 mb-1">Packets Out</p>
                        <p className="text-lg font-semibold text-gray-900">{iface.packets_out.toLocaleString()}</p>
                      </div>
                    </div>
                  </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Terminal Tab */}
          {activeTab === 'terminal' && (
            <div>
              <h2 className="text-xl font-bold text-gray-900 mb-4">SSH Terminal</h2>
              <div className="bg-gray-900 rounded-lg p-4 font-mono text-sm">
                <div className="text-green-400 mb-2">
                  Connected to {device.hostname} ({device.ip_address})
                </div>
                <div className="space-y-1 mb-4 max-h-96 overflow-y-auto">
                  {terminalOutput.length === 0 ? (
                    <div className="text-gray-500">Type a command to execute...</div>
                  ) : (
                    terminalOutput.map((line, index) => (
                      <div key={index} className={line.startsWith('$') ? 'text-green-400' : 'text-gray-300'}>
                        {line}
                      </div>
                    ))
                  )}
                </div>
                <div className="flex items-center space-x-2">
                  <span className="text-green-400">$</span>
                  <input
                    type="text"
                    value={terminalCommand}
                    onChange={(e) => setTerminalCommand(e.target.value)}
                    onKeyPress={(e) => e.key === 'Enter' && handleTerminalCommand()}
                    placeholder="show version, show ip interface brief, etc."
                    className="flex-1 bg-transparent text-gray-100 outline-none"
                  />
                </div>
                <div className="mt-4 text-xs text-gray-500">
                  Press Enter to execute. Example commands: show version, show interfaces, show ip route
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
