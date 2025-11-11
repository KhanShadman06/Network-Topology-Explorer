import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import ReactFlow, {
  Node,
  Edge,
  Controls,
  Background,
  useNodesState,
  useEdgesState,
  MarkerType,
  Panel,
  NodeProps,
} from 'reactflow';
import 'reactflow/dist/style.css';
import { topologyAPI } from '../services/api';
import { Router, HardDrive, Shield, Server, Wifi, ZoomIn, ZoomOut, Maximize, RefreshCw } from 'lucide-react';

const deviceTypeIcons: Record<string, any> = {
  router: Router,
  switch: HardDrive,
  firewall: Shield,
  server: Server,
  ap: Wifi,
};

const deviceTypeColors: Record<string, string> = {
  router: '#3B82F6',
  switch: '#10B981',
  firewall: '#EF4444',
  server: '#8B5CF6',
  ap: '#F59E0B',
};

// Custom Node Component
const CustomNode = ({ data }: NodeProps) => {
  const navigate = useNavigate();
  const Icon = deviceTypeIcons[data.type] || HardDrive;
  const color = deviceTypeColors[data.type] || '#6B7280';

  const handleClick = (e: React.MouseEvent) => {
    e.stopPropagation();
    if (data.deviceId) {
      navigate(`/devices/${data.deviceId}`);
    }
  };

  return (
    <div 
      className="px-4 py-3 shadow-lg rounded-lg bg-white border-2 hover:shadow-xl transition-all cursor-pointer"
      style={{ borderColor: color, minWidth: 180 }}
      onClick={handleClick}
      title="Click to view device details"
    >
      <div className="flex items-center space-x-2">
        <div className="p-2 rounded-lg" style={{ backgroundColor: `${color}20` }}>
          <Icon className="w-5 h-5" style={{ color }} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="font-semibold text-gray-800 text-sm truncate">{data.label}</div>
          <div className="text-xs text-gray-500 truncate">{data.ip}</div>
        </div>
      </div>
      <div className="mt-2 text-xs">
        <div className="flex justify-between items-center">
          <span className="text-gray-500 capitalize">{data.type}</span>
          <span
            className={`px-2 py-0.5 rounded-full text-xs font-medium ${
              data.status === 'active'
                ? 'bg-green-100 text-green-700'
                : data.status === 'error'
                ? 'bg-red-100 text-red-700'
                : 'bg-gray-100 text-gray-700'
            }`}
          >
            {data.status}
          </span>
        </div>
      </div>
    </div>
  );
};

const nodeTypes = {
  custom: CustomNode,
};

export default function TopologyView() {
  const [nodes, setNodes, onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);
  const [autoLayout, setAutoLayout] = useState(true);

  const { data: topologyData, isLoading, refetch } = useQuery({
    queryKey: ['topology'],
    queryFn: topologyAPI.get,
    refetchInterval: 30000, // Refresh every 30 seconds
  });

  // Convert API data to React Flow format
  useEffect(() => {
    if (!topologyData) return;

    const { devices, connections } = topologyData;

    // Create nodes
    const flowNodes: Node[] = devices.map((device, index) => {
      const angle = (2 * Math.PI * index) / devices.length;
      const radius = Math.max(300, devices.length * 50);

      return {
        id: device.id,
        type: 'custom',
        position: autoLayout
          ? {
              x: 400 + radius * Math.cos(angle),
              y: 300 + radius * Math.sin(angle),
            }
          : { x: 100 + index * 250, y: 100 + (index % 3) * 200 },
        data: {
          label: device.hostname,
          ip: device.ip_address,
          type: device.device_type,
          status: device.status,
          vendor: device.vendor,
          model: device.model,
          deviceId: device.id, // Pass device ID for navigation
        },
      };
    });

    // Create edges
    const flowEdges: Edge[] = connections.map((conn, index) => ({
      id: conn.id || `edge-${index}`,
      source: conn.source_device_id,
      target: conn.target_device_id,
      type: 'smoothstep',
      animated: conn.status === 'active',
      style: {
        stroke: conn.status === 'active' ? '#10B981' : '#9CA3AF',
        strokeWidth: 2,
      },
      markerEnd: {
        type: MarkerType.ArrowClosed,
        color: conn.status === 'active' ? '#10B981' : '#9CA3AF',
      },
      label: conn.connection_type,
      labelStyle: {
        fill: '#6B7280',
        fontSize: 12,
      },
      labelBgStyle: {
        fill: 'white',
        fillOpacity: 0.8,
      },
    }));

    setNodes(flowNodes);
    setEdges(flowEdges);
  }, [topologyData, autoLayout, setNodes, setEdges]);

  const handleRefresh = useCallback(() => {
    refetch();
  }, [refetch]);

  const handleAutoLayout = useCallback(() => {
    setAutoLayout(!autoLayout);
  }, [autoLayout]);

  if (isLoading) {
    return (
      <div className="h-[calc(100vh-12rem)] bg-white rounded-lg shadow-md flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Loading topology...</p>
        </div>
      </div>
    );
  }

  if (!topologyData?.devices || topologyData.devices.length === 0) {
    return (
      <div className="h-[calc(100vh-12rem)] bg-white rounded-lg shadow-md flex items-center justify-center">
        <div className="text-center max-w-md">
          <HardDrive className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-gray-600 mb-2">No Network Topology Yet</h3>
          <p className="text-gray-500 mb-6">
            Add devices to your network to see them visualized here. The topology will show how all your
            devices are connected.
          </p>
          <a
            href="/devices"
            className="inline-block px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
          >
            Add Your First Device
          </a>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Info Banner */}
      <div className="bg-blue-50 border-l-4 border-blue-500 p-4 rounded">
        <div className="flex items-start">
          <div className="flex-shrink-0">
            <svg className="h-5 w-5 text-blue-500" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
            </svg>
          </div>
          <div className="ml-3 flex-1">
            <p className="text-sm text-blue-700">
              <strong>Interactive Topology Map:</strong> Drag nodes to rearrange, zoom with mouse wheel, 
              pan by dragging the background. Animated edges show active connections.
            </p>
          </div>
        </div>
      </div>

      {/* Topology Canvas */}
      <div className="h-[calc(100vh-16rem)] bg-white rounded-lg shadow-md overflow-hidden">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          nodeTypes={nodeTypes}
          fitView
          attributionPosition="bottom-left"
        >
          <Background color="#E5E7EB" gap={16} />
          <Controls />
          
          {/* Custom Control Panel */}
          <Panel position="top-right" className="bg-white rounded-lg shadow-lg p-2 space-y-2">
            <button
              onClick={handleRefresh}
              className="flex items-center space-x-2 px-3 py-2 text-sm bg-white hover:bg-gray-50 border border-gray-200 rounded-lg transition-colors w-full"
              title="Refresh topology data from server"
            >
              <RefreshCw className="w-4 h-4" />
              <span>Refresh</span>
            </button>
            
            <button
              onClick={handleAutoLayout}
              className="flex items-center space-x-2 px-3 py-2 text-sm bg-white hover:bg-gray-50 border border-gray-200 rounded-lg transition-colors w-full"
              title={autoLayout ? 'Switch to grid layout' : 'Switch to circular layout'}
            >
              <Maximize className="w-4 h-4" />
              <span>{autoLayout ? 'Grid' : 'Circle'}</span>
            </button>
          </Panel>

          {/* Legend */}
          <Panel position="bottom-right" className="bg-white rounded-lg shadow-lg p-4">
            <h4 className="font-semibold text-gray-800 mb-2 text-sm">Device Types</h4>
            <div className="space-y-1.5">
              {Object.entries(deviceTypeColors).map(([type, color]) => {
                const Icon = deviceTypeIcons[type];
                return (
                  <div key={type} className="flex items-center space-x-2 text-xs">
                    <div className="p-1 rounded" style={{ backgroundColor: `${color}20` }}>
                      <Icon className="w-3 h-3" style={{ color }} />
                    </div>
                    <span className="text-gray-600 capitalize">{type}</span>
                  </div>
                );
              })}
            </div>
            <div className="mt-3 pt-3 border-t border-gray-200">
              <div className="flex items-center space-x-2 text-xs mb-1">
                <div className="w-8 h-0.5 bg-green-500"></div>
                <span className="text-gray-600">Active Connection</span>
              </div>
              <div className="flex items-center space-x-2 text-xs">
                <div className="w-8 h-0.5 bg-gray-400"></div>
                <span className="text-gray-600">Inactive Connection</span>
              </div>
            </div>
          </Panel>

          {/* Stats Panel */}
          <Panel position="top-left" className="bg-white rounded-lg shadow-lg p-4">
            <div className="space-y-2 text-sm">
              <div className="flex items-center justify-between space-x-4">
                <span className="text-gray-500">Devices:</span>
                <span className="font-semibold text-gray-800">{topologyData.metadata.total_devices}</span>
              </div>
              <div className="flex items-center justify-between space-x-4">
                <span className="text-gray-500">Connections:</span>
                <span className="font-semibold text-gray-800">{topologyData.metadata.total_connections}</span>
              </div>
            </div>
          </Panel>
        </ReactFlow>
      </div>

      {/* Help Text */}
      <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
        <h4 className="font-semibold text-gray-800 mb-2 text-sm">💡 Quick Tips:</h4>
        <ul className="text-sm text-gray-600 space-y-1">
          <li>• <strong>Drag nodes:</strong> Click and drag any device to reposition it</li>
          <li>• <strong>Zoom:</strong> Use mouse wheel or the +/- controls to zoom in and out</li>
          <li>• <strong>Pan:</strong> Click and drag the background to move around</li>
          <li>• <strong>Fit view:</strong> Click the square icon in controls to fit all nodes</li>
          <li>• <strong>Auto-update:</strong> Topology refreshes automatically every 30 seconds</li>
        </ul>
      </div>
    </div>
  );
}
