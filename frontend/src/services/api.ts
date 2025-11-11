import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    return Promise.reject(error);
  }
);

export interface DeviceConnectionSettings {
  ssh_port?: number;
  snmp_port?: number;
  api_port?: number;
}

export interface DeviceServiceEndpoint {
  name: string;
  port?: number;
  available_from?: string;
  certificate?: string;
  tls_version?: string;
  enabled?: boolean;
}

export interface DeviceCustomAttributes {
  connection_protocol?: string;
  connection_settings?: DeviceConnectionSettings;
  connection_notes?: string;
  service_endpoints?: DeviceServiceEndpoint[];
  [key: string]: any;
}

export interface Device {
  id: string;
  hostname: string;
  ip_address: string;
  management_ip?: string;
  device_type: string;
  vendor?: string;
  model?: string;
  os_version?: string;
  serial_number?: string;
  location?: string;
  custom_attributes?: DeviceCustomAttributes;
  status: string;
  last_discovered?: string;
  last_seen?: string;
  created_at: string;
  updated_at: string;
}

export interface Connection {
  id: string;
  source_device_id: string;
  source_interface_id?: string;
  target_device_id: string;
  target_interface_id?: string;
  connection_type: string;
  bandwidth?: number;
  status: string;
  created_at: string;
}

export interface Site {
  id: string;
  name: string;
  address?: string;
  city?: string;
  country?: string;
  latitude?: number;
  longitude?: number;
  contact_name?: string;
  contact_email?: string;
  contact_phone?: string;
  created_at: string;
}

export interface TopologyData {
  devices: Device[];
  connections: Connection[];
  metadata: {
    total_devices: number;
    total_connections: number;
    timestamp: string;
  };
}

// Device APIs
export const deviceAPI = {
  getAll: async () => {
    const response = await api.get<{ devices: Device[]; total: number }>('/api/v1/devices/');
    return response.data;
  },
  
  getById: async (id: string) => {
    const response = await api.get<Device>(`/api/v1/devices/${id}`);
    return response.data;
  },
  
  create: async (device: Partial<Device>) => {
    const response = await api.post<Device>('/api/v1/devices/', device);
    return response.data;
  },
  
  update: async (id: string, device: Partial<Device>) => {
    const response = await api.put<Device>(`/api/v1/devices/${id}`, device);
    return response.data;
  },
  
  delete: async (id: string) => {
    await api.delete(`/api/v1/devices/${id}`);
  },
};

// Topology APIs
export const topologyAPI = {
  get: async () => {
    const response = await api.get<TopologyData>('/api/v1/topology/');
    return response.data;
  },
};

// Connection APIs
export const connectionAPI = {
  getAll: async () => {
    const response = await api.get<{ connections: Connection[]; total: number }>('/api/v1/connections/');
    return response.data;
  },
  
  create: async (connection: Partial<Connection>) => {
    const response = await api.post<Connection>('/api/v1/connections/', connection);
    return response.data;
  },
  
  delete: async (id: string) => {
    await api.delete(`/api/v1/connections/${id}`);
  },
};

// Site APIs
export const siteAPI = {
  getAll: async () => {
    const response = await api.get<{ sites: Site[]; total: number }>('/api/v1/sites/');
    return response.data;
  },
  
  create: async (site: Partial<Site>) => {
    const response = await api.post<Site>('/api/v1/sites/', site);
    return response.data;
  },
  
  delete: async (id: string) => {
    await api.delete(`/api/v1/sites/${id}`);
  },
};

// Flow interfaces
export interface FlowTalker {
  ip_address: string;
  total_bytes: number;
  total_packets: number;
  flow_count: number;
  bandwidth_mbps: number;
  direction: string;
}

export interface DeviceFlowStats {
  ip_address: string;
  time_range: {
    start: string;
    end: string;
    hours: number;
  };
  total_traffic: {
    sent_bytes: number;
    received_bytes: number;
    total_bytes: number;
    sent_packets: number;
    received_packets: number;
    total_packets: number;
  };
  protocols: Array<{
    protocol: string;
    protocol_number: number;
    bytes: number;
    packets: number;
    percentage: number;
  }>;
  top_conversations: Array<{
    peer_ip: string;
    direction: string;
    bytes: number;
    packets: number;
  }>;
}

export interface InterfaceFlowStats {
  device_id: string;
  interface_name: string;
  time_range: {
    start: string;
    end: string;
    hours: number;
  };
  traffic_summary: {
    inbound_bytes: number;
    outbound_bytes: number;
    total_bytes: number;
    inbound_packets: number;
    outbound_packets: number;
    total_packets: number;
  };
  top_source_ips: Array<{
    ip_address: string;
    bytes: number;
    packets: number;
  }>;
  top_destination_ips: Array<{
    ip_address: string;
    bytes: number;
    packets: number;
  }>;
}

export interface ProtocolStats {
  protocol: string;
  protocol_number: number;
  total_bytes: number;
  total_packets: number;
  percentage: number;
}

export interface ConversationStats {
  source_ip: string;
  destination_ip: string;
  total_bytes: number;
  total_packets: number;
  flow_count: number;
  protocols: string[];
}

export interface FlowCollectorStats {
  time_range: {
    start: string;
    end: string;
    hours: number;
  };
  statistics: {
    total_flows: number;
    total_bytes: number;
    total_packets: number;
    unique_source_ips: number;
    unique_destination_ips: number;
    devices_exporting_flows: number;
  };
}

// OLT/ONU interfaces
export interface OLT {
  id: string;
  device_id: string;
  vendor: string;
  model: string;
  firmware_version?: string;
  serial_number: string;
  pon_technology: string;
  max_pon_ports?: number;
  active_pon_ports?: number;
  max_onus_per_port?: number;
  total_onus_supported?: number;
  current_onu_count?: number;
  management_vlan?: number;
  location?: string;
  created_at?: string;
  updated_at?: string;
  device?: {
    hostname: string;
    ip_address: string;
    status: string;
  };
}

export interface PONInterface {
  id: string;
  olt_id: string;
  interface_name: string;
  interface_index?: number;
  port_number?: number;
  slot_number?: number;
  admin_status: string;
  oper_status: string;
  tx_power_dbm?: number;
  rx_power_dbm?: number;
  temperature_celsius?: number;
  voltage_volts?: number;
  bias_current_ma?: number;
  pon_technology?: string;
  wavelength_nm?: number;
  upstream_wavelength_nm?: number;
  max_distance_km?: number;
  split_ratio: string;
  max_onus: number;
  active_onus?: number;
  rx_bytes?: number;
  tx_bytes?: number;
  rx_packets?: number;
  tx_packets?: number;
  rx_errors?: number;
  tx_errors?: number;
  last_polled?: string;
}

export interface ONU {
  id: string;
  olt_id: string;
  pon_interface_id: string;
  onu_id: number;
  serial_number: string;
  mac_address?: string;
  vendor_id?: string;
  customer_name?: string;
  customer_id?: string;
  service_profile?: string;
  installation_address?: string;
  state: string;
  rx_power_dbm?: number;
  tx_power_dbm?: number;
  distance_meters?: number;
  firmware_version?: string;
  uptime_seconds?: number;
  first_seen?: string;
  last_seen?: string;
}

export interface OLTStatistics {
  olt_id: string;
  onu_states: Record<string, number>;
  pon_statistics: {
    total_ports: number;
    total_active_onus: number;
    avg_tx_power_dbm: number;
    avg_rx_power_dbm: number;
    avg_temperature_celsius: number;
  };
  capacity: {
    total_capacity: number;
    current_count: number;
    utilization_percent: number;
  };
}

// Flow APIs
export const flowAPI = {
  getTopTalkers: async (hours: number = 24, limit: number = 10, direction: string = 'both') => {
    const response = await api.get<{ talkers: FlowTalker[]; time_range: any }>(
      `/api/v1/flows/top-talkers?hours=${hours}&limit=${limit}&direction=${direction}`
    );
    return response.data;
  },

  getDeviceStats: async (ip: string, hours: number = 24) => {
    const response = await api.get<DeviceFlowStats>(`/api/v1/flows/device/${ip}?hours=${hours}`);
    return response.data;
  },

  getInterfaceStats: async (deviceId: string, interfaceName: string, hours: number = 24) => {
    const response = await api.get<InterfaceFlowStats>(
      `/api/v1/flows/interface/${deviceId}/${interfaceName}?hours=${hours}`
    );
    return response.data;
  },

  getProtocols: async (hours: number = 24, limit: number = 10) => {
    const response = await api.get<{ protocols: ProtocolStats[]; time_range: any }>(
      `/api/v1/flows/protocols?hours=${hours}&limit=${limit}`
    );
    return response.data;
  },

  getConversations: async (hours: number = 24, limit: number = 10) => {
    const response = await api.get<{ conversations: ConversationStats[]; time_range: any }>(
      `/api/v1/flows/conversations?hours=${hours}&limit=${limit}`
    );
    return response.data;
  },

  getStats: async (hours: number = 24) => {
    const response = await api.get<FlowCollectorStats>(`/api/v1/flows/stats?hours=${hours}`);
    return response.data;
  },

  cleanup: async (days: number) => {
    const response = await api.delete(`/api/v1/flows/cleanup?days=${days}`);
    return response.data;
  },
};

// OLT APIs
export const oltAPI = {
  getAll: async (vendor?: string, ponTechnology?: string) => {
    let url = '/api/v1/olts/olts';
    const params = new URLSearchParams();
    if (vendor) params.append('vendor', vendor);
    if (ponTechnology) params.append('pon_technology', ponTechnology);
    if (params.toString()) url += `?${params.toString()}`;
    
    const response = await api.get<{ olts: OLT[]; total: number }>(url);
    return response.data;
  },
  
  getById: async (id: string) => {
    const response = await api.get<OLT>(`/api/v1/olts/olts/${id}`);
    return response.data;
  },
  
  create: async (data: {
    device_id: string;
    vendor: string;
    model: string;
    serial_number: string;
    pon_technology: string;
    firmware_version?: string;
    max_pon_ports?: number;
    max_onus_per_port?: number;
    location?: string;
  }) => {
    const response = await api.post('/api/v1/olts/olts', data);
    return response.data;
  },
  
  update: async (id: string, data: Partial<OLT>) => {
    const response = await api.put(`/api/v1/olts/olts/${id}`, data);
    return response.data;
  },
  
  delete: async (id: string) => {
    await api.delete(`/api/v1/olts/olts/${id}`);
  },
  
  getStatistics: async (id: string) => {
    const response = await api.get<OLTStatistics>(`/api/v1/olts/olts/${id}/statistics`);
    return response.data;
  },
};

// PON Interface APIs
export const ponAPI = {
  getByOLT: async (oltId: string, status?: string) => {
    let url = `/api/v1/olts/olts/${oltId}/pon-interfaces`;
    if (status) url += `?status=${status}`;
    
    const response = await api.get<{ pon_interfaces: PONInterface[]; total: number }>(url);
    return response.data;
  },
  
  getById: async (id: string) => {
    const response = await api.get<PONInterface>(`/api/v1/olts/pon-interfaces/${id}`);
    return response.data;
  },
  
  create: async (oltId: string, data: {
    interface_name: string;
    port_number?: number;
    slot_number?: number;
    pon_technology?: string;
    split_ratio?: string;
    max_onus?: number;
  }) => {
    const response = await api.post(`/api/v1/olts/olts/${oltId}/pon-interfaces`, data);
    return response.data;
  },
};

// ONU APIs
export const onuAPI = {
  getByOLT: async (oltId: string, ponInterfaceId?: string, state?: string, customerName?: string) => {
    let url = `/api/v1/olts/olts/${oltId}/onus`;
    const params = new URLSearchParams();
    if (ponInterfaceId) params.append('pon_interface_id', ponInterfaceId);
    if (state) params.append('state', state);
    if (customerName) params.append('customer_name', customerName);
    if (params.toString()) url += `?${params.toString()}`;
    
    const response = await api.get<{ onus: ONU[]; total: number }>(url);
    return response.data;
  },
  
  getById: async (id: string) => {
    const response = await api.get<ONU>(`/api/v1/olts/onus/${id}`);
    return response.data;
  },
  
  create: async (oltId: string, data: {
    pon_interface_id: string;
    onu_id: number;
    serial_number: string;
    customer_name?: string;
    customer_id?: string;
    installation_address?: string;
    service_profile?: string;
  }) => {
    const response = await api.post(`/api/v1/olts/olts/${oltId}/onus`, data);
    return response.data;
  },
  
  update: async (id: string, data: Partial<ONU>) => {
    const response = await api.put(`/api/v1/olts/onus/${id}`, data);
    return response.data;
  },
  
  delete: async (id: string) => {
    await api.delete(`/api/v1/olts/onus/${id}`);
  },
};

// Health Check
export const healthAPI = {
  check: async () => {
    const response = await api.get('/health');
    return response.data;
  },
  
  ready: async () => {
    const response = await api.get('/health/ready');
    return response.data;
  },
};

export default api;
