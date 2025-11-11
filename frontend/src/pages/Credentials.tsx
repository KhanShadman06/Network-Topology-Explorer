import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Key,
  Plus,
  Edit,
  Trash2,
  Eye,
  EyeOff,
  Save,
  X,
  CheckCircle,
  AlertCircle,
  TestTube
} from 'lucide-react';
import api from '../services/api';

interface Credential {
  id: string;
  name: string;
  username?: string;
  credential_type: string;
  created_at: string;
  updated_at: string;
}

export default function Credentials() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [formData, setFormData] = useState({
    name: '',
    credential_type: 'ssh',
    username: '',
    password: '',
    snmp_community: '',
    enable_password: '',
  });

  // Fetch credentials
  const { data, isLoading } = useQuery({
    queryKey: ['credentials'],
    queryFn: async () => {
      const response = await api.get('/api/v1/credentials/');
      return response.data;
    },
    refetchInterval: 30000,
  });

  const credentials = data?.credentials || [];

  // Create credential
  const createCredential = useMutation({
    mutationFn: async (data: any) => {
      const response = await api.post('/api/v1/credentials/', data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credentials'] });
      resetForm();
    },
  });

  // Update credential
  const updateCredential = useMutation({
    mutationFn: async ({ id, data }: { id: string; data: any }) => {
      const response = await api.put(`/api/v1/credentials/${id}`, data);
      return response.data;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credentials'] });
      resetForm();
    },
  });

  // Delete credential
  const deleteCredential = useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/api/v1/credentials/${id}`);
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['credentials'] });
    },
  });

  // Test credential
  const testCredential = useMutation({
    mutationFn: async ({ id, test_ip }: { id: string; test_ip: string }) => {
      const response = await api.post(`/api/v1/credentials/${id}/test`, { test_ip });
      return response.data;
    },
  });

  const resetForm = () => {
    setFormData({
      name: '',
      credential_type: 'ssh',
      username: '',
      password: '',
      snmp_community: '',
      enable_password: '',
    });
    setShowForm(false);
    setEditingId(null);
    setShowPassword(false);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (editingId) {
      updateCredential.mutate({ id: editingId, data: formData });
    } else {
      createCredential.mutate(formData);
    }
  };

  const handleEdit = (credential: Credential) => {
    setEditingId(credential.id);
    setFormData({
      name: credential.name,
      credential_type: credential.credential_type,
      username: credential.username || '',
      password: '',
      snmp_community: '',
      enable_password: '',
    });
    setShowForm(true);
  };

  const handleDelete = (id: string) => {
    if (confirm('Are you sure you want to delete this credential? This cannot be undone.')) {
      deleteCredential.mutate(id);
    }
  };

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'ssh':
        return '🔐';
      case 'snmp':
        return '📡';
      case 'api':
        return '🔌';
      default:
        return '🔑';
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
          <h1 className="text-3xl font-bold text-gray-900">Credentials Management</h1>
          <p className="text-gray-600 mt-2">
            Securely store and manage device credentials for SSH, SNMP, and API access
          </p>
        </div>
        <button
          onClick={() => setShowForm(true)}
          className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 flex items-center space-x-2"
        >
          <Plus className="w-4 h-4" />
          <span>Add Credential</span>
        </button>
      </div>

      {/* Create/Edit Form */}
      {showForm && (
        <div className="bg-white rounded-lg shadow p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-gray-900">
              {editingId ? 'Edit Credential' : 'New Credential'}
            </h2>
            <button onClick={resetForm} className="text-gray-400 hover:text-gray-600">
              <X className="w-5 h-5" />
            </button>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {/* Name */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Credential Name *
                </label>
                <input
                  type="text"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                  placeholder="Production SSH Keys"
                  required
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>

              {/* Type */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Credential Type *
                </label>
                <select
                  value={formData.credential_type}
                  onChange={(e) => setFormData({ ...formData, credential_type: e.target.value })}
                  className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                >
                  <option value="ssh">SSH (Username/Password)</option>
                  <option value="snmp">SNMP (Community String)</option>
                  <option value="api">API Token</option>
                </select>
              </div>
            </div>

            {/* SSH/Username Fields */}
            {(formData.credential_type === 'ssh' || formData.credential_type === 'api') && (
              <>
                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Username
                  </label>
                  <input
                    type="text"
                    value={formData.username}
                    onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                    placeholder="admin"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                  />
                </div>

                <div>
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    Password
                  </label>
                  <div className="relative">
                    <input
                      type={showPassword ? 'text' : 'password'}
                      value={formData.password}
                      onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                      placeholder="••••••••"
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent pr-10"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPassword(!showPassword)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                    >
                      {showPassword ? (
                        <EyeOff className="w-4 h-4" />
                      ) : (
                        <Eye className="w-4 h-4" />
                      )}
                    </button>
                  </div>
                </div>

                {formData.credential_type === 'ssh' && (
                  <div>
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                      Enable Password (Optional)
                    </label>
                    <input
                      type={showPassword ? 'text' : 'password'}
                      value={formData.enable_password}
                      onChange={(e) => setFormData({ ...formData, enable_password: e.target.value })}
                      placeholder="••••••••"
                      className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                    />
                  </div>
                )}
              </>
            )}

            {/* SNMP Fields */}
            {formData.credential_type === 'snmp' && (
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">
                  Community String
                </label>
                <div className="relative">
                  <input
                    type={showPassword ? 'text' : 'password'}
                    value={formData.snmp_community}
                    onChange={(e) => setFormData({ ...formData, snmp_community: e.target.value })}
                    placeholder="public"
                    className="w-full px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent pr-10"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                  >
                    {showPassword ? (
                      <EyeOff className="w-4 h-4" />
                    ) : (
                      <Eye className="w-4 h-4" />
                    )}
                  </button>
                </div>
              </div>
            )}

            {/* Submit Buttons */}
            <div className="flex items-center space-x-3 pt-4">
              <button
                type="submit"
                disabled={createCredential.isPending || updateCredential.isPending}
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

      {/* Credentials List */}
      <div className="bg-white rounded-lg shadow">
        <div className="p-6 border-b border-gray-200">
          <div className="flex items-center space-x-2">
            <Key className="w-5 h-5 text-gray-600" />
            <h2 className="text-lg font-semibold text-gray-900">
              Stored Credentials ({credentials.length})
            </h2>
          </div>
        </div>

        {credentials.length === 0 ? (
          <div className="p-12 text-center">
            <Key className="w-16 h-16 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No Credentials Yet</h3>
            <p className="text-gray-600 mb-4">
              Add your first credential to start managing device access
            </p>
            <button
              onClick={() => setShowForm(true)}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 inline-flex items-center space-x-2"
            >
              <Plus className="w-4 h-4" />
              <span>Add Credential</span>
            </button>
          </div>
        ) : (
          <div className="divide-y divide-gray-200">
            {credentials.map((credential: Credential) => (
              <div key={credential.id} className="p-6 hover:bg-gray-50">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-4 flex-1">
                    <div className="text-3xl">{getTypeIcon(credential.credential_type)}</div>
                    <div className="flex-1">
                      <div className="flex items-center space-x-3 mb-1">
                        <h3 className="text-lg font-semibold text-gray-900">
                          {credential.name}
                        </h3>
                        <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                          {credential.credential_type.toUpperCase()}
                        </span>
                      </div>
                      <div className="flex items-center space-x-4 text-sm text-gray-600">
                        {credential.username && (
                          <span>Username: {credential.username}</span>
                        )}
                        <span>Password: ••••••••</span>
                        <span>Created: {new Date(credential.created_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                  </div>

                  {/* Actions */}
                  <div className="flex items-center space-x-2">
                    <button
                      onClick={() => handleEdit(credential)}
                      className="p-2 text-blue-600 hover:bg-blue-50 rounded-lg"
                      title="Edit"
                    >
                      <Edit className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => handleDelete(credential.id)}
                      className="p-2 text-red-600 hover:bg-red-50 rounded-lg"
                      title="Delete"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Security Notice */}
      <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
        <div className="flex items-start space-x-3">
          <AlertCircle className="w-5 h-5 text-yellow-600 mt-0.5" />
          <div>
            <h3 className="text-sm font-medium text-yellow-800 mb-1">Security Notice</h3>
            <p className="text-sm text-yellow-700">
              All credentials are encrypted at rest using AES-256 encryption. Passwords are never
              displayed or transmitted in plain text. Use strong, unique passwords for each credential set.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
