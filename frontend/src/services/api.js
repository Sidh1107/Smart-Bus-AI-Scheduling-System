import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function extractApiErrorMessage(error, fallback = 'Request failed. Please check the backend server.') {
  if (!error) return fallback;
  const data = error.response?.data;
  if (data?.message) return data.message;
  if (typeof data?.detail === 'string') return data.detail;
  if (Array.isArray(data?.detail) && data.detail.length > 0) {
    return data.detail.map((item) => item.msg || JSON.stringify(item)).join(' | ');
  }
  if (error.message) return error.message;
  return fallback;
}

export async function fetchHealth() {
  const response = await apiClient.get('/health');
  return response.data;
}

export async function fetchRoutes() {
  const response = await apiClient.get('/routes');
  return response.data;
}

export async function fetchBuses(availableOnly = false) {
  const response = await apiClient.get('/buses', {
    params: availableOnly ? { available_only: true } : undefined,
  });
  return response.data;
}

export async function runAllocation(payload) {
  const response = await apiClient.post('/allocate', payload);
  return response.data;
}

export async function runSimulation(payload) {
  const response = await apiClient.post('/simulate', payload);
  return response.data;
}
