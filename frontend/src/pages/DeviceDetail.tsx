import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, HardDrive, Activity, Clock, MapPin } from 'lucide-react';
import { deviceAPI } from '../services/api';

export default function DeviceDetail() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();

  const { data: device, isLoading } = useQuery({
    queryKey: ['device', id],
    queryFn: () => deviceAPI.getById(id!),
    enabled: !!id,
  });

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  if (!device) {
    return (
      <div className="text-center py-12">
        <p className="text-gray-600">Device not found</p>
        <button
          onClick={() => navigate('/devices')}
          className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700"
        >
          Back to Devices
        </button>
      </div>
    );
  }

  const connectionSettings = device.custom_attributes?.connection_settings;
  const connectionProtocol = device.custom_attributes?.connection_protocol;
  const connectionNotes = device.custom_attributes?.connection_notes;
  const serviceEndpoints = device.custom_attributes?.service_endpoints || [];
  const hasConnectionInfo =
    !!connectionProtocol ||
    !!connectionNotes ||
    !!(
      connectionSettings &&
      (connectionSettings.ssh_port || connectionSettings.snmp_port || connectionSettings.api_port)
    );
  const hasServiceEndpoints = serviceEndpoints.length > 0;

  return (
    <div className="space-y-6">
      {/* Back Button */}
      <button
        onClick={() => navigate('/devices')}
        className="flex items-center space-x-2 text-gray-600 hover:text-gray-800"
      >
        <ArrowLeft className="w-5 h-5" />
        <span>Back to Devices</span>
      </button>

      {/* Device Header */}
      <div className="bg-white rounded-lg shadow-md p-6">
        <div className="flex items-start justify-between">
          <div className="flex items-center space-x-4">
            <div className="p-4 bg-blue-100 rounded-lg">
              <HardDrive className="w-8 h-8 text-blue-600" />
            </div>
            <div>
              <h1 className="text-2xl font-bold text-gray-800">{device.hostname}</h1>
              <p className="text-gray-600">{device.ip_address}</p>
            </div>
          </div>
          <span
            className={`px-4 py-2 rounded-full text-sm font-medium ${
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

      {/* Device Details */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Device Information</h2>
          <div className="space-y-3">
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">Type:</span>
              <span className="font-medium text-gray-800 capitalize">{device.device_type}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">Vendor:</span>
              <span className="font-medium text-gray-800">{device.vendor || 'N/A'}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">Model:</span>
              <span className="font-medium text-gray-800">{device.model || 'N/A'}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">OS Version:</span>
              <span className="font-medium text-gray-800">{device.os_version || 'N/A'}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Serial Number:</span>
              <span className="font-medium text-gray-800">{device.serial_number || 'N/A'}</span>
            </div>
          </div>
        </div>

        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Location & Network</h2>
          <div className="space-y-3">
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">Location:</span>
              <span className="font-medium text-gray-800">{device.location || 'N/A'}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">Management IP:</span>
              <span className="font-medium text-gray-800">{device.management_ip || 'N/A'}</span>
            </div>
            <div className="flex justify-between border-b pb-2">
              <span className="text-gray-600">Last Seen:</span>
              <span className="font-medium text-gray-800">
                {device.last_seen ? new Date(device.last_seen).toLocaleString() : 'Never'}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600">Created:</span>
              <span className="font-medium text-gray-800">
                {new Date(device.created_at).toLocaleDateString()}
              </span>
            </div>
          </div>
        </div>
      </div>

      {hasConnectionInfo && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Connection Settings</h2>
          <div className="space-y-3">
            {connectionProtocol && (
              <div className="flex justify-between border-b pb-2">
                <span className="text-gray-600">Preferred Protocol:</span>
                <span className="font-medium text-gray-800 uppercase">{connectionProtocol}</span>
              </div>
            )}
            {connectionSettings?.ssh_port && (
              <div className="flex justify-between border-b pb-2">
                <span className="text-gray-600">SSH/Telnet Port:</span>
                <span className="font-medium text-gray-800">{connectionSettings.ssh_port}</span>
              </div>
            )}
            {connectionSettings?.snmp_port && (
              <div className="flex justify-between border-b pb-2">
                <span className="text-gray-600">SNMP Port:</span>
                <span className="font-medium text-gray-800">{connectionSettings.snmp_port}</span>
              </div>
            )}
            {connectionSettings?.api_port && (
              <div className="flex justify-between border-b pb-2">
                <span className="text-gray-600">API Port:</span>
                <span className="font-medium text-gray-800">{connectionSettings.api_port}</span>
              </div>
            )}
            {connectionNotes && (
              <div>
                <span className="text-gray-600 block mb-1">Notes:</span>
                <p className="text-gray-800 whitespace-pre-line">{connectionNotes}</p>
              </div>
            )}
          </div>
        </div>
      )}
      {hasServiceEndpoints && (
        <div className="bg-white rounded-lg shadow-md p-6">
          <h2 className="text-lg font-semibold text-gray-800 mb-4">Service Ports</h2>
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-gray-200 text-sm">
              <thead className="bg-gray-50">
                <tr>
                  <th className="px-4 py-2 text-left font-semibold text-gray-600">Name</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-600">Port</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-600">Available From</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-600">Certificate</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-600">TLS Version</th>
                  <th className="px-4 py-2 text-left font-semibold text-gray-600">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {serviceEndpoints.map((service, index) => (
                  <tr key={`${service.name || 'service'}-${index}`}>
                    <td className="px-4 py-2 text-gray-800 capitalize">{service.name || '—'}</td>
                    <td className="px-4 py-2 text-gray-800">{service.port ?? '—'}</td>
                    <td className="px-4 py-2 text-gray-600">{service.available_from || '—'}</td>
                    <td className="px-4 py-2 text-gray-600">{service.certificate || '—'}</td>
                    <td className="px-4 py-2 text-gray-600">{service.tls_version || '—'}</td>
                    <td className="px-4 py-2">
                      <span
                        className={`px-2 py-0.5 rounded-full text-xs font-semibold ${
                          service.enabled === false
                            ? 'bg-gray-100 text-gray-600'
                            : 'bg-green-100 text-green-700'
                        }`}
                      >
                        {service.enabled === false ? 'Disabled' : 'Enabled'}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
