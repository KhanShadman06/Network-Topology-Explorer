import { useEffect, useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Plus, Search, Trash2, Edit, X, Server, Router, Shield, HardDrive, Wifi } from 'lucide-react';
import toast from 'react-hot-toast';
import { deviceAPI, Device, DeviceConnectionSettings, DeviceServiceEndpoint } from '../services/api';

const deviceTypeIcons: Record<string, any> = {
  router: Router,
  switch: HardDrive,
  firewall: Shield,
  server: Server,
  ap: Wifi,
};

const deviceTypeColors: Record<string, string> = {
  router: 'bg-blue-100 text-blue-600',
  switch: 'bg-green-100 text-green-600',
  firewall: 'bg-red-100 text-red-600',
  server: 'bg-purple-100 text-purple-600',
  ap: 'bg-yellow-100 text-yellow-600',
};

const mikrotikServiceDefaults: DeviceServiceEndpoint[] = [
  { name: 'api', port: 8728, available_from: '0.0.0.0/0', tls_version: 'any', enabled: false },
  {
    name: 'api-ssl',
    port: 8729,
    available_from: '0.0.0.0/0',
    certificate: 'none',
    tls_version: 'any',
    enabled: false,
  },
  { name: 'ftp', port: 21, tls_version: 'any', enabled: true },
  { name: 'ssh', port: 2203, tls_version: 'any', enabled: false },
  { name: 'telnet', port: 23, tls_version: 'any', enabled: true },
  { name: 'winbox', port: 8985, tls_version: 'any', enabled: false },
  { name: 'www', port: 8090, tls_version: 'any', enabled: false },
  { name: 'www-ssl', port: 443, certificate: 'none', tls_version: 'any', enabled: true },
];

export default function DeviceList() {
  const [searchTerm, setSearchTerm] = useState('');
  const [showAddModal, setShowAddModal] = useState(false);
  const [editingDevice, setEditingDevice] = useState<Device | null>(null);
  const [serviceEndpoints, setServiceEndpoints] = useState<DeviceServiceEndpoint[]>([]);
  const queryClient = useQueryClient();

  const { data: devicesData, isLoading } = useQuery({
    queryKey: ['devices'],
    queryFn: deviceAPI.getAll,
  });

  const createMutation = useMutation({
    mutationFn: deviceAPI.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['devices'] });
      queryClient.invalidateQueries({ queryKey: ['topology'] });
      toast.success('Device added successfully! 🎉');
      setShowAddModal(false);
      setServiceEndpoints([]);
    },
    onError: () => {
      toast.error('Failed to add device. Please try again.');
    },
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<Device> }) =>
      deviceAPI.update(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['devices'] });
      queryClient.invalidateQueries({ queryKey: ['topology'] });
      toast.success('Device updated successfully! ✅');
      setEditingDevice(null);
      setServiceEndpoints([]);
    },
    onError: () => {
      toast.error('Failed to update device. Please try again.');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: deviceAPI.delete,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['devices'] });
      queryClient.invalidateQueries({ queryKey: ['topology'] });
      toast.success('Device deleted successfully! 🗑️');
    },
    onError: () => {
      toast.error('Failed to delete device. Please try again.');
    },
  });

  const devices = devicesData?.devices || [];
  const filteredDevices = devices.filter(
    (device) =>
      device.hostname.toLowerCase().includes(searchTerm.toLowerCase()) ||
      device.ip_address.includes(searchTerm) ||
      device.device_type.toLowerCase().includes(searchTerm.toLowerCase())
  );
  useEffect(() => {
    if (editingDevice) {
      setServiceEndpoints(editingDevice.custom_attributes?.service_endpoints || []);
    } else if (showAddModal) {
      setServiceEndpoints([]);
    }
  }, [editingDevice, showAddModal]);
  const editingConnectionSettings: DeviceConnectionSettings =
    editingDevice?.custom_attributes?.connection_settings || {};
  const editingConnectionProtocol = editingDevice?.custom_attributes?.connection_protocol || '';
  const editingConnectionNotes = editingDevice?.custom_attributes?.connection_notes || '';

  const handleSubmit = (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget);
    const data: Partial<Device> = {
      hostname: formData.get('hostname') as string,
      ip_address: formData.get('ip_address') as string,
      management_ip: formData.get('management_ip') as string || undefined,
      device_type: formData.get('device_type') as string,
      vendor: formData.get('vendor') as string || undefined,
      model: formData.get('model') as string || undefined,
      location: formData.get('location') as string || undefined,
    };
    const parsePortValue = (value: FormDataEntryValue | null) => {
      if (!value || typeof value !== 'string') return undefined;
      const trimmed = value.trim();
      if (!trimmed) return undefined;
      const parsed = Number(trimmed);
      return Number.isFinite(parsed) ? parsed : undefined;
    };
    const customAttributesPayload: Record<string, any> = editingDevice?.custom_attributes
      ? { ...editingDevice.custom_attributes }
      : {};
    const connectionSettingsPayload: Record<string, any> = editingDevice?.custom_attributes?.connection_settings
      ? { ...editingDevice.custom_attributes.connection_settings }
      : {};

    const sshPort = parsePortValue(formData.get('ssh_port'));
    if (sshPort !== undefined) {
      connectionSettingsPayload.ssh_port = sshPort;
    } else {
      delete connectionSettingsPayload.ssh_port;
    }

    const snmpPort = parsePortValue(formData.get('snmp_port'));
    if (snmpPort !== undefined) {
      connectionSettingsPayload.snmp_port = snmpPort;
    } else {
      delete connectionSettingsPayload.snmp_port;
    }

    const apiPort = parsePortValue(formData.get('api_port'));
    if (apiPort !== undefined) {
      connectionSettingsPayload.api_port = apiPort;
    } else {
      delete connectionSettingsPayload.api_port;
    }

    if (Object.keys(connectionSettingsPayload).length > 0) {
      customAttributesPayload.connection_settings = connectionSettingsPayload;
    } else {
      delete customAttributesPayload.connection_settings;
    }

    const connectionProtocolValue = formData.get('connection_protocol');
    const connectionProtocol =
      typeof connectionProtocolValue === 'string' ? connectionProtocolValue : '';
    if (connectionProtocol) {
      customAttributesPayload.connection_protocol = connectionProtocol;
    } else {
      delete customAttributesPayload.connection_protocol;
    }

    const connectionNotesValue = formData.get('connection_notes');
    const connectionNotes =
      typeof connectionNotesValue === 'string' ? connectionNotesValue.trim() : '';
    if (connectionNotes) {
      customAttributesPayload.connection_notes = connectionNotes;
    } else {
      delete customAttributesPayload.connection_notes;
    }

    const sanitizedServiceEndpoints = serviceEndpoints
      .map((endpoint) => {
        const name = (endpoint.name || '').trim();
        const port = typeof endpoint.port === 'number' && Number.isFinite(endpoint.port) ? endpoint.port : undefined;
        const available_from = endpoint.available_from?.trim() || undefined;
        const certificate = endpoint.certificate?.trim() || undefined;
        const tls_version = endpoint.tls_version?.trim() || undefined;
        const enabled = endpoint.enabled ?? true;
        return {
          name,
          port,
          available_from,
          certificate,
          tls_version,
          enabled,
        };
      })
      .filter((endpoint) => endpoint.name && endpoint.port);

    if (sanitizedServiceEndpoints.length > 0) {
      customAttributesPayload.service_endpoints = sanitizedServiceEndpoints;
    } else {
      delete customAttributesPayload.service_endpoints;
    }

    if (Object.keys(customAttributesPayload).length > 0) {
      data.custom_attributes = customAttributesPayload;
    } else if (editingDevice?.custom_attributes) {
      data.custom_attributes = {};
    }

    if (editingDevice) {
      updateMutation.mutate({ id: editingDevice.id, data });
    } else {
      createMutation.mutate(data);
    }
  };

  const handleDelete = (id: string, hostname: string) => {
    if (window.confirm(`Are you sure you want to delete "${hostname}"? This action cannot be undone.`)) {
      deleteMutation.mutate(id);
    }
  };

  const handleCloseModal = () => {
    setShowAddModal(false);
    setEditingDevice(null);
    setServiceEndpoints([]);
  };

  const handleAddServiceRow = () => {
    setServiceEndpoints((prev) => [
      ...prev,
      { name: '', port: undefined, available_from: '', tls_version: 'any', enabled: true },
    ]);
  };

  const handleRemoveServiceRow = (index: number) => {
    setServiceEndpoints((prev) => prev.filter((_, i) => i !== index));
  };

  const updateServiceEndpoint = (index: number, updates: Partial<DeviceServiceEndpoint>) => {
    setServiceEndpoints((prev) => {
      const updated = [...prev];
      const current = updated[index] || {};
      updated[index] = { ...current, ...updates };
      return updated;
    });
  };

  const handleServicePortChange = (index: number, value: string) => {
    const trimmed = value.trim();
    const parsed = trimmed === '' ? undefined : Number(trimmed);
    updateServiceEndpoint(index, {
      port: typeof parsed === 'number' && Number.isFinite(parsed) ? parsed : undefined,
    });
  };

  const handleLoadMikrotikDefaults = () => {
    setServiceEndpoints(mikrotikServiceDefaults.map((svc) => ({ ...svc })));
  };

  return (
    <div className="space-y-6">
      {/* Header Actions */}
      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div className="relative flex-1 max-w-md">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-5 h-5" />
          <input
            type="text"
            placeholder="Search by hostname, IP, or device type..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
        </div>
        <button
          onClick={() => {
            setEditingDevice(null);
            setServiceEndpoints([]);
            setShowAddModal(true);
          }}
          className="flex items-center space-x-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors shadow-md hover:shadow-lg"
          title="Add a new network device to your infrastructure"
        >
          <Plus className="w-5 h-5" />
          <span>Add Device</span>
        </button>
      </div>

      {/* Devices Grid */}
      {isLoading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {[1, 2, 3, 4, 5, 6].map((i) => (
            <div key={i} className="bg-white rounded-lg shadow-md p-6 animate-pulse">
              <div className="h-6 bg-gray-200 rounded w-3/4 mb-4"></div>
              <div className="h-4 bg-gray-200 rounded w-1/2 mb-2"></div>
              <div className="h-4 bg-gray-200 rounded w-full"></div>
            </div>
          ))}
        </div>
      ) : filteredDevices.length === 0 ? (
        <div className="bg-white rounded-lg shadow-md p-12 text-center">
          <HardDrive className="w-16 h-16 text-gray-300 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-gray-600 mb-2">
            {searchTerm ? 'No devices found' : 'No devices yet'}
          </h3>
          <p className="text-gray-400 mb-6">
            {searchTerm
              ? 'Try adjusting your search terms'
              : 'Get started by adding your first network device'}
          </p>
          {!searchTerm && (
            <button
              onClick={() => setShowAddModal(true)}
              className="px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
            >
              Add Your First Device
            </button>
          )}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredDevices.map((device) => {
            const Icon = deviceTypeIcons[device.device_type] || HardDrive;
            const colorClass = deviceTypeColors[device.device_type] || 'bg-gray-100 text-gray-600';
            const connectionSettings = device.custom_attributes?.connection_settings;
            const connectionProtocol = device.custom_attributes?.connection_protocol;
            const portBadges: string[] = [];
            if (connectionSettings?.ssh_port) {
              portBadges.push(`SSH ${connectionSettings.ssh_port}`);
            }
            if (connectionSettings?.snmp_port) {
              portBadges.push(`SNMP ${connectionSettings.snmp_port}`);
            }
            if (connectionSettings?.api_port) {
              portBadges.push(`API ${connectionSettings.api_port}`);
            }
            const deviceServiceEndpoints = device.custom_attributes?.service_endpoints || [];
            const enabledServiceBadges = deviceServiceEndpoints
              .filter((service) => service.enabled !== false && service.name && service.port)
              .map((service) => `${service.name} (${service.port})`);
            
            return (
              <div
                key={device.id}
                className="bg-white rounded-lg shadow-md hover:shadow-lg transition-shadow p-6 border-t-4 border-blue-500"
              >
                <div className="flex items-start justify-between mb-4">
                  <div className={`p-3 rounded-lg ${colorClass}`}>
                    <Icon className="w-6 h-6" />
                  </div>
                  <div className="flex space-x-2">
                    <button
                      onClick={() => setEditingDevice(device)}
                      className="p-2 text-gray-400 hover:text-blue-600 hover:bg-blue-50 rounded transition-colors"
                      title="Edit this device's information"
                    >
                      <Edit className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(device.id, device.hostname)}
                      className="p-2 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded transition-colors"
                      title="Delete this device permanently"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                
                <h3 className="text-lg font-semibold text-gray-800 mb-1">{device.hostname}</h3>
                <p className="text-sm text-gray-500 mb-3">{device.ip_address}</p>
                
                <div className="space-y-2 text-sm">
                  <div className="flex justify-between">
                    <span className="text-gray-500">Type:</span>
                    <span className="font-medium text-gray-700 capitalize">{device.device_type}</span>
                  </div>
                  {device.vendor && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">Vendor:</span>
                      <span className="font-medium text-gray-700">{device.vendor}</span>
                    </div>
                  )}
                  {device.model && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">Model:</span>
                      <span className="font-medium text-gray-700">{device.model}</span>
                    </div>
                  )}
                  {device.location && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">Location:</span>
                      <span className="font-medium text-gray-700">{device.location}</span>
                    </div>
                  )}
                  {connectionProtocol && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">Protocol:</span>
                      <span className="font-medium text-gray-700 uppercase">
                        {connectionProtocol}
                      </span>
                    </div>
                  )}
                  {portBadges.length > 0 && (
                    <div className="flex justify-between">
                      <span className="text-gray-500">Ports:</span>
                      <span className="font-medium text-gray-700 text-right">
                        {portBadges.join(' • ')}
                      </span>
                    </div>
                  )}
                  {enabledServiceBadges.length > 0 && (
                    <div>
                      <span className="text-gray-500">Services:</span>
                      <div className="text-gray-700 font-medium text-sm flex flex-wrap gap-1 mt-1">
                        {enabledServiceBadges.slice(0, 3).map((badge) => (
                          <span
                            key={badge}
                            className="px-2 py-0.5 bg-blue-50 text-blue-700 rounded-full"
                          >
                            {badge}
                          </span>
                        ))}
                        {enabledServiceBadges.length > 3 && (
                          <span className="text-gray-500">
                            +{enabledServiceBadges.length - 3} more
                          </span>
                        )}
                      </div>
                    </div>
                  )}
                  <div className="flex justify-between items-center pt-2 border-t">
                    <span className="text-gray-500">Status:</span>
                    <span
                      className={`px-2 py-1 rounded-full text-xs font-medium ${
                        device.status === 'active'
                          ? 'bg-green-100 text-green-700'
                          : device.status === 'error'
                          ? 'bg-red-100 text-red-700'
                          : 'bg-gray-100 text-gray-700'
                      }`}
                    >
                      {device.status}
                    </span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Add/Edit Modal */}
      {(showAddModal || editingDevice) && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6 border-b border-gray-200 flex items-center justify-between sticky top-0 bg-white">
              <h3 className="text-xl font-bold text-gray-800">
                {editingDevice ? 'Edit Device' : 'Add New Device'}
              </h3>
              <button
                onClick={handleCloseModal}
                className="p-1 hover:bg-gray-100 rounded"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            
            <form onSubmit={handleSubmit} className="p-6 space-y-4">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Hostname <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    name="hostname"
                    defaultValue={editingDevice?.hostname}
                    required
                    placeholder="e.g., core-router-1"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="text-xs text-gray-500 mt-1">Unique name for this device</p>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    IP Address <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    name="ip_address"
                    defaultValue={editingDevice?.ip_address}
                    required
                    placeholder="e.g., 192.168.1.1"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="text-xs text-gray-500 mt-1">Primary IP address</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Device Type <span className="text-red-500">*</span>
                  </label>
                  <select
                    name="device_type"
                    defaultValue={editingDevice?.device_type || 'router'}
                    required
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  >
                    <option value="router">Router</option>
                    <option value="switch">Switch</option>
                    <option value="firewall">Firewall</option>
                    <option value="server">Server</option>
                    <option value="ap">Access Point</option>
                  </select>
                  <p className="text-xs text-gray-500 mt-1">Type of network device</p>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Management IP
                  </label>
                  <input
                    type="text"
                    name="management_ip"
                    defaultValue={editingDevice?.management_ip || ''}
                    placeholder="e.g., 10.0.0.1"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="text-xs text-gray-500 mt-1">Optional management interface</p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Vendor
                  </label>
                  <input
                    type="text"
                    name="vendor"
                    defaultValue={editingDevice?.vendor || ''}
                    placeholder="e.g., Cisco, Juniper, Mikrotik"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="text-xs text-gray-500 mt-1">Device manufacturer</p>
                </div>
                
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Model
                  </label>
                  <input
                    type="text"
                    name="model"
                    defaultValue={editingDevice?.model || ''}
                    placeholder="e.g., ASR9000, EX4300"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                  <p className="text-xs text-gray-500 mt-1">Device model number</p>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Location
                </label>
                <input
                  type="text"
                  name="location"
                  defaultValue={editingDevice?.location || ''}
                  placeholder="e.g., Data Center A, Building 1 Floor 2"
                  className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
                <p className="text-xs text-gray-500 mt-1">Physical location of the device</p>
              </div>

              <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 space-y-4">
                <div>
                  <h4 className="text-md font-semibold text-gray-800">Connection Settings</h4>
                  <p className="text-sm text-gray-500">
                    Optional overrides for how this platform should reach the device
                  </p>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      Preferred Protocol
                    </label>
                    <select
                      name="connection_protocol"
                      defaultValue={editingConnectionProtocol}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    >
                      <option value="">Select protocol (optional)</option>
                      <option value="ssh">SSH</option>
                      <option value="telnet">Telnet</option>
                      <option value="api">API</option>
                      <option value="snmp">SNMP</option>
                      <option value="other">Other</option>
                    </select>
                    <p className="text-xs text-gray-500 mt-1">Used for runbooks & automations</p>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      SSH / Telnet Port
                    </label>
                    <input
                      type="number"
                      name="ssh_port"
                      defaultValue={editingConnectionSettings.ssh_port ?? ''}
                      placeholder="22 (default)"
                      min={1}
                      max={65535}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                    <p className="text-xs text-gray-500 mt-1">Leave blank to use default (22)</p>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      SNMP Port
                    </label>
                    <input
                      type="number"
                      name="snmp_port"
                      defaultValue={editingConnectionSettings.snmp_port ?? ''}
                      placeholder="161 (default)"
                      min={1}
                      max={65535}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                    <p className="text-xs text-gray-500 mt-1">Leave blank to use default (161)</p>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">
                      API Port
                    </label>
                    <input
                      type="number"
                      name="api_port"
                      defaultValue={editingConnectionSettings.api_port ?? ''}
                      placeholder="443"
                      min={1}
                      max={65535}
                      className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                    <p className="text-xs text-gray-500 mt-1">Optional. Use for REST/NETCONF access.</p>
                  </div>
                </div>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-1">
                    Connection Notes
                  </label>
                  <textarea
                    name="connection_notes"
                    defaultValue={editingConnectionNotes}
                    rows={3}
                    placeholder="Any special instructions (jump host, VLAN, cabling details, etc.)"
                    className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>
              </div>

              <div className="bg-gray-50 border border-gray-200 rounded-lg p-4 space-y-4">
                <div className="flex flex-col gap-2 md:flex-row md:items-center md:justify-between">
                  <div>
                    <h4 className="text-md font-semibold text-gray-800">Service Endpoints</h4>
                    <p className="text-sm text-gray-500">
                      Track Mikrotik/RouterOS service ports, source filters, and TLS requirements.
                    </p>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      onClick={handleLoadMikrotikDefaults}
                      className="px-3 py-1.5 text-sm border border-gray-300 rounded-md text-gray-700 hover:bg-gray-100"
                    >
                      Load MikroTik defaults
                    </button>
                    <button
                      type="button"
                      onClick={handleAddServiceRow}
                      className="px-3 py-1.5 text-sm border border-blue-200 text-blue-600 rounded-md hover:bg-blue-50"
                    >
                      Add Service
                    </button>
                  </div>
                </div>
                {serviceEndpoints.length === 0 ? (
                  <p className="text-sm text-gray-500">No services defined yet.</p>
                ) : (
                  <div className="space-y-3">
                    {serviceEndpoints.map((endpoint, index) => (
                      <div
                        key={`${endpoint.name || 'service'}-${index}`}
                        className="bg-white border border-gray-200 rounded-lg p-3 space-y-3"
                      >
                        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-2">
                          <h5 className="font-semibold text-gray-800">
                            Service {index + 1}: {endpoint.name || 'Unnamed'}
                          </h5>
                          <div className="flex items-center gap-3">
                            <label className="inline-flex items-center text-sm text-gray-600">
                              <input
                                type="checkbox"
                                className="mr-2 rounded border-gray-300"
                                checked={endpoint.enabled ?? true}
                                onChange={(e) => updateServiceEndpoint(index, { enabled: e.target.checked })}
                              />
                              Enabled
                            </label>
                            <button
                              type="button"
                              className="text-red-500 text-sm hover:text-red-600"
                              onClick={() => handleRemoveServiceRow(index)}
                            >
                              Remove
                            </button>
                          </div>
                        </div>
                        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                          <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Name</label>
                            <input
                              type="text"
                              value={endpoint.name || ''}
                              onChange={(e) => updateServiceEndpoint(index, { name: e.target.value })}
                              placeholder="e.g., api-ssl"
                              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            />
                          </div>
                          <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Port</label>
                            <input
                              type="number"
                              value={endpoint.port ?? ''}
                              onChange={(e) => handleServicePortChange(index, e.target.value)}
                              min={1}
                              max={65535}
                              placeholder="8728"
                              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            />
                          </div>
                          <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Available From</label>
                            <input
                              type="text"
                              value={endpoint.available_from || ''}
                              onChange={(e) => updateServiceEndpoint(index, { available_from: e.target.value })}
                              placeholder="0.0.0.0/0"
                              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            />
                          </div>
                          <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">Certificate</label>
                            <input
                              type="text"
                              value={endpoint.certificate || ''}
                              onChange={(e) => updateServiceEndpoint(index, { certificate: e.target.value })}
                              placeholder="none"
                              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            />
                          </div>
                          <div>
                            <label className="block text-sm font-medium text-gray-700 mb-1">TLS Version</label>
                            <input
                              type="text"
                              value={endpoint.tls_version || ''}
                              onChange={(e) => updateServiceEndpoint(index, { tls_version: e.target.value })}
                              placeholder="any"
                              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                            />
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex justify-end space-x-3 pt-4 border-t">
                <button
                  type="button"
                  onClick={handleCloseModal}
                  className="px-4 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={createMutation.isPending || updateMutation.isPending}
                  className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  {createMutation.isPending || updateMutation.isPending
                    ? 'Saving...'
                    : editingDevice
                    ? 'Update Device'
                    : 'Add Device'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
