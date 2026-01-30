import axios from 'axios'

// Detect environment
const isElectron = typeof globalThis.window !== 'undefined' && globalThis.navigator?.userAgent.includes('Electron')

// Backend URL - connects to local Django server
const BACKEND_URL = 'http://localhost:8000'

const api = axios.create({
  baseURL: `${BACKEND_URL}/api/v1`,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 30000, // Increased timeout for operations
})

// Request interceptor - add headers for Electron app
api.interceptors.request.use(
  (config) => {
    // Add Electron app header for local authentication
    if (isElectron) {
      config.headers['X-Electron-App'] = 'true'
    }
    
    // Try to get token from localStorage (for web usage)
    try {
      const authData = localStorage.getItem('auth-storage')
      if (authData) {
        const { state } = JSON.parse(authData)
        if (state?.token) {
          config.headers.Authorization = `Bearer ${state.token}`
        }
      }
    } catch {
      // No auth data - desktop app uses local auth
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor - handle errors gracefully
api.interceptors.response.use(
  (response) => response,
  async (error) => {
    // Handle network errors gracefully
    if (error.code === 'ERR_NETWORK' || error.code === 'ECONNREFUSED') {
      console.warn('Backend not available, returning empty data')
      // Return empty data structure based on expected response
      const url = error.config?.url || ''
      if (url.includes('/stats')) {
        return { 
          data: {
            total: 0, applied: 0, interviews: 0, offers: 0, pending: 0, rejected: 0,
            by_status: {}, weekly_applications: [0,0,0,0,0,0,0]
          }, 
          status: 200 
        }
      }
      if (url.includes('/dashboard/context')) {
        return {
          data: {
            profile: null,
            preferences: null,
            master_resume: null,
            jobs: []
          },
          status: 200
        }
      }
      return { data: { results: [], count: 0 }, status: 200 }
    }
    
    // Handle 401 - for web app redirect to login, for desktop app this shouldn't happen
    if (error.response?.status === 401) {
      if (isElectron) {
        // In Electron, 401 shouldn't happen - log it for debugging
        console.error('Unexpected 401 in Electron app - backend auth may not be configured correctly')
      } else {
        // Clear auth and let app handle redirect (web only)
        localStorage.removeItem('auth-storage')
      }
    }
    
    throw error
  }
)

// Health check function
export const checkBackendHealth = async (): Promise<boolean> => {
  try {
    const response = await api.get('/health/')
    return response.data?.status === 'ok'
  } catch {
    return false
  }
}

export default api
