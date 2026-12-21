/**
 * Chronyx Frontend Service Boundaries
 *
 * Prepared for future FastAPI backend integration.
 * Currently, no backend is connected and no network requests or simulated responses are executed.
 */

export interface ServiceStatus {
  connected: boolean;
  baseUrl: string | null;
  message: string;
}

export const BACKEND_STATUS: ServiceStatus = {
  connected: false,
  baseUrl: null,
  message: 'Backend service is not connected. Configure a FastAPI endpoint in Settings when ready.',
};

export interface ChronyxApiClient {
  getStatus: () => ServiceStatus;
}

export const chronyxApi: ChronyxApiClient = {
  getStatus: () => BACKEND_STATUS,
};
