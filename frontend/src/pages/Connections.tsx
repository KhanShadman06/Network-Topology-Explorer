import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Link as LinkIcon,
  Plus,
  Edit,
  Trash2,
  Save,
  X,
  Activity,
  TrendingUp,
  AlertTriangle,
  CheckCircle,
  Search
} from 'lucide-react';
import api, { deviceAPI } from '../services/api';

interface Connection {
  id: string;
  source_device_id: string;
  source_interface_id?: string;
  target_device_id: string;
  target_interface_id?: string;
  link_type: string;
  status: string;
  bandwidth?: number;
  latency?: number;
  packet_loss?: number;
  discovery_protocol?: string;
  created_at: string;
  source_device?: {
    hostname: string;
    ip_address: string;
  };
  target_device?: {
    hostname: string;
    ip_address: string;
  };
}

interface Device {
  id: string;
  hostname: string;
  ip_address: string;
}

interface Interface {
  id: string;
  name: string;
  interface_type: string;
}

export default function Connections() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [searchTerm, setSearchTerm] = useState('');
  const [filterType, setFilterType] = useState<string>('all');
  const [filterStatus, setFilterStatus] = useState<string>('all');
  
  const [formData, setFormData] = useState({
    source_device_id: '',
    source_interface_id: '',
    target_device_id: '',
    target_interface_id: '',
    link_type: 'physical',
    bandwidth: '',
  });

  // Fetch connections
  const { data: connectionsData, isLoading } = useQuery({
    queryKey: ['connections'],
    queryFn: async () => {
      const response = await api.get('/api/v1/connections/');
      return response.data;
    },
    refetchInterval: 30000,
  });

  // Fetch devices for dropdowns
  const { data: devicesData } = useQuery({
    queryKey: ['devices'],
    queryFn: () => deviceAPI.getAll(),
  });

  // Fetch interfaces for source device
  const { data: sourceInterfacesData } = useQuery({
    queryKey: ['interfaces', formData.source_device_id],
    queryFn: async () => {
      if (!formData.source_device_id) return { interfaces: [] };
      const response = await api.get(`/api/v1/devices/${formData.source_device_id}/interfaces`);
      return response.data;
    },
    enabled: !!formData.source_device_id,
  });

  // Fetch interfaces for target device
  const { data: targetInterfacesData } = useQuery({
    queryKey: ['interfaces', formData.target_device_id],
    queryFn: async () => {
      if (!formData.target_device_id) return { interfaces: [] };
      const response = await api.get(`/api/v1/devices/${formData.target_device_id}/interfaces`);
      return response.data;
    },
    enabled: !!formData.target_device_id,
  });

  const connections = connectionsData?.connections || [];
  const devices = devicesData?.devices || [];
  const sourceInterfaces = sourceInterfacesData?.interfaces || [];
  const targetInterfaces = targetInterfacesData?.interfaces || [];

  // Filter connections
  const filteredConnections = connections.filter((conn: Connection) => {
    const matchesSearch = 
      conn.source_device?.hostname?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      conn.target_device?.hostname?.toLowerCase().includes(searchTerm.toLowerCase()) ||
      conn.source_device?.ip_address?.includes(searchTerm) ||
      conn.target_device?.ip_address?.includes(searchTerm);

    const matchesType = filterType === 'all' || conn.link_type === filterType;
    const matchesStatus = filterStatus === 'all' || conn.status === filterStatus;

    return matchesSearch && matchesType && matchesStatus;
  });

  // Create connection
  const createConnection = useMutation({
    mutationFn: async (data: any) => {
      const response = await api.post('/api/v1/connections/', data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['connections'] });
      queryClient.invalidateQueries({ queryKey: ['topology'] });
      resetForm();
    },
  });

  // Update connection
  const updateConnection = useMutation({
    mutationFn: async ({ id, data }: { id: string; data: any }) => {
      const response = await api.put(`/api/v1/connections/${id}`, data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['connections'] });
      queryClient.invalidateQueries({ queryKey: ['topology'] });
      resetForm();
    },
  });

  // Delete connection
  const deleteConnection = useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/api/v1/connections/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['connections'] });
      queryClient.invalidateQueries({ queryKey: ['topology'] });
    },
  });

  const resetForm = () => {
    setFormData({
      source_device_id: '',
      source_interface_id: '',
      target_device_id: '',
      target_interface_id: '',
      link_type: 'physical',
      bandwidth: '',
    });
    setShowForm(false);
    setEditingId(null);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      ...formData,
      bandwidth: formData.bandwidth ? parseInt(formData.bandwidth) : undefined,
    };

    if (editingId) {
      updateConnection.mutate({ id: editingId, data: payload });
    } else {
      createConnection.mutate(payload);
    }
  };

  const handleEdit = (connection: Connection) => {
    setEditingId(connection.id);
    setFormData({
      source_device_id: connection.source_device_id,
      source_interface_id: connection.source_interface_id || '',
      target_device_id: connection.target_device_id,
      target_interface_id: connection.target_interface_id || '',
      link_type: connection.link_type,
      bandwidth: connection.bandwidth?.toString() || '',
    });
    setShowForm(true);
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to delete this connection?')) {
      deleteConnection.mutate(id);
    }
  };

  const formatBandwidth = (bps?: number) => {
    if (!bps) return '-';
    if (bps >= 1_000_000_000) return `${(bps / 1_000_000_000).toFixed(1)} Gbps`;
    if (bps >= 1_000_000) return `${(bps / 1_000_000).toFixed(1)} Mbps`;
    if (bps >= 1_000) return `${(bps / 1_000).toFixed(1)} Kbps`;
    return `${bps} bps`;
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'up':
        return <CheckCircle className="w-4 h-4 text-green-600" />;
      case 'down':
        return <AlertTriangle className="w-4 h-4 text-red-600" />;
      default:
        return <Activity className="w-4 h-4 text-gray-400" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'up':
        return 'bg-green-100 text-green-800';
      case 'down':
        return 'bg-red-100 text-red-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  const getLinkTypeColor = (type: string) => {
    switch (type) {
      case 'physical':
        return 'bg-blue-100 text-blue-800';
      case 'logical':
        return 'bg-purple-100 text-purple-800';
      case 'vpn':
        return 'bg-orange-100 text-orange-800';
      default:
        return 'bg-gray-100 text-gray-800';
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">Connections Management</h1>
          <p className="text-gray-600 mt-2">
            Manage network connections between devices
          </p>
        </div>
        <button
          onClick={() => setShowForm(true)}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 flex items-center space-x-2"
        >
          <Plus className="w-4 h-4" />
          <span>Add Connection</span>
        </button>
      </div>

      {/* Statistics Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Total Connections</p>
              <p className="text-2xl font-bold text-gray-900">{connections.length}</p>
            </div>
            <div className="p-3 bg-blue-100 rounded-lg">
              <LinkIcon className="w-6 h-6 text-blue-600" />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Active</p>
              <p className="text-2xl font-bold text-gray-900">
                {connections.filter((c: Connection) => c.status === 'up').length}
              </p>
            </div>
            <div className="p-3 bg-green-100 rounded-lg">
              <CheckCircle className="w-6 h-6 text-green-600" />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Down</p>
              <p className="text-2xl font-bold text-gray-900">
                {connections.filter((c: Connection) => c.status === 'down').length}
              </p>
            </div>
            <div className="p-3 bg-red-100 rounded-lg">
              <AlertTriangle className="w-6 h-6 text-red-600" />
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-gray-600">Avg Bandwidth</p>
              <p className="text-2xl font-bold text-gray-900">
                {formatBandwidth(
                  connections.reduce((sum: number, c: Connection) => sum + (c.bandwidth || 0), 0) /
                    connections.length || 0
                )}
              </p>
            </div>
            <div className="p-3 bg-purple-100 rounded-lg">
              <TrendingUp className="w-6 h-6 text-purple-600" />
            </div>
          </div>
        </div>
      </div>

      {/* Filters */}
      <div className="bg-white rounded-lg shadow p-4">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {/* Search */}
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search devices..."
              className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          {/* Type Filter */}
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="all">All Types</option>
            <option value="physical">Physical</option>
            <option value="logical">Logical</option>
            <option value="vpn">VPN</option>
          </select>

          {/* Status Filter */}
          <select
            value={filterStatus}
            onChange={(e) => setFilterStatus(e.target.value)}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          >
            <option value="all">All Status</option>
            <option value="up">Up</option>
            <option value="down">Down</option>
            <option value="unknown">Unknown</option>
          </select>
        </div>
      </div>

      {/* Create/Edit Form */}
      {showForm && (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">
              {editingId ? 'Edit Connection' : 'New Connection'}
            </h2>
            <button onClick={resetForm} className="text-gray-400 hover:text-gray-600">
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Source Device */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Source Device *
                </label>
                <select
                  value={formData.source_device_id}
                  onChange={(e) => {
                    setFormData({ ...formData, source_device_id: e.target.value, source_interface_id: '' });
                  }}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="">Select device...</option>
                  {devices.map((device: Device) => (
                    <option key={device.id} value={device.id}>
                      {device.hostname} ({device.ip_address})
                    </option>
                  ))}
                </select>
              </div>

              {/* Source Interface */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Source Interface
                </label>
                <select
                  value={formData.source_interface_id}
                  onChange={(e) => setFormData({ ...formData, source_interface_id: e.target.value })}
                  disabled={!formData.source_device_id}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
                >
                  <option value="">Select interface...</option>
                  {sourceInterfaces.map((intf: Interface) => (
                    <option key={intf.id} value={intf.id}>
                      {intf.name} ({intf.interface_type})
                    </option>
                  ))}
                </select>
              </div>

              {/* Target Device */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Target Device *
                </label>
                <select
                  value={formData.target_device_id}
                  onChange={(e) => {
                    setFormData({ ...formData, target_device_id: e.target.value, target_interface_id: '' });
                  }}
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="">Select device...</option>
                  {devices.map((device: Device) => (
                    <option key={device.id} value={device.id}>
                      {device.hostname} ({device.ip_address})
                    </option>
                  ))}
                </select>
              </div>

              {/* Target Interface */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Target Interface
                </label>
                <select
                  value={formData.target_interface_id}
                  onChange={(e) => setFormData({ ...formData, target_interface_id: e.target.value })}
                  disabled={!formData.target_device_id}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent disabled:bg-gray-100"
                >
                  <option value="">Select interface...</option>
                  {targetInterfaces.map((intf: Interface) => (
                    <option key={intf.id} value={intf.id}>
                      {intf.name} ({intf.interface_type})
                    </option>
                  ))}
                </select>
              </div>

              {/* Link Type */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Link Type *
                </label>
                <select
                  value={formData.link_type}
                  onChange={(e) => setFormData({ ...formData, link_type: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="physical">Physical</option>
                  <option value="logical">Logical</option>
                  <option value="vpn">VPN</option>
                </select>
              </div>

              {/* Bandwidth */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Bandwidth (bps)
                </label>
                <input
                  type="number"
                  value={formData.bandwidth}
                  onChange={(e) => setFormData({ ...formData, bandwidth: e.target.value })}
                  placeholder="1000000000 (1 Gbps)"
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>
            </div>

            {/* Submit Buttons */}
            <div className="flex items-center space-x-3 pt-4">
              <button
                type="submit"
                disabled={createConnection.isPending || updateConnection.isPending}
                className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed flex items-center space-x-2"
              >
                <Save className="w-4 h-4" />
                <span>{editingId ? 'Update' : 'Create'}</span>
              </button>
              <button
                type="button"
                onClick={resetForm}
                className="px-6 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Connections Table */}
      <div className="bg-white rounded-lg shadow overflow-hidden">
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center space-x-2">
            <LinkIcon className="w-5 h-5 text-gray-600" />
            <h2 className="text-lg font-semibold text-gray-900">
              All Connections ({filteredConnections.length})
            </h2>
          </div>
        </div>

        {filteredConnections.length === 0 ? (
          <div className="p-12 text-center">
            <LinkIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Connections Found</h3>
            <p className="text-gray-600 mb-4">
              {connections.length === 0
                ? 'Create your first connection between devices'
                : 'No connections match your filters'}
            </p>
            {connections.length === 0 && (
              <button
                onClick={() => setShowForm(true)}
                className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 inline-flex items-center space-x-2"
              >
                <Plus className="w-4 h-4" />
                <span>Add Connection</span>
              </button>
            )}
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full">
              <thead className="bg-gray-50 border-b border-gray-200">
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Source</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Target</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Type</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Status</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Bandwidth</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Latency</th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {filteredConnections.map((connection: Connection) => (
                  <tr key={connection.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4">
                      <div className="text-sm font-medium text-gray-900">
                        {connection.source_device?.hostname || 'Unknown'}
                      </div>
                      <div className="text-sm text-gray-500">
                        {connection.source_device?.ip_address}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <div className="text-sm font-medium text-gray-900">
                        {connection.target_device?.hostname || 'Unknown'}
                      </div>
                      <div className="text-sm text-gray-500">
                        {connection.target_device?.ip_address}
                      </div>
                    </td>
                    <td className="px-6 py-4">
                      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getLinkTypeColor(connection.link_type)}`}>
                        {connection.link_type}
                      </span>
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center space-x-2">
                        {getStatusIcon(connection.status)}
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${getStatusColor(connection.status)}`}>
                          {connection.status}
                        </span>
                      </div>
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {formatBandwidth(connection.bandwidth)}
                    </td>
                    <td className="px-6 py-4 text-sm text-gray-600">
                      {connection.latency ? `${connection.latency.toFixed(2)} ms` : '-'}
                    </td>
                    <td className="px-6 py-4">
                      <div className="flex items-center space-x-2">
                        <button
                          onClick={() => handleEdit(connection)}
                          className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg"
                          title="Edit"
                        >
                          <Edit className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => handleDelete(connection.id)}
                          className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                          title="Delete"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
