import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import api from '../lib/api'

interface User {
  id: string
  email: string
  first_name: string
  last_name: string
}

interface AuthState {
  user: User | null
  token: string | null
  refreshToken: string | null
  isAuthenticated: boolean
  isLoading: boolean
  error: string | null
  login: (email: string, password: string) => Promise<void>
  logout: () => void
  register: (data: RegisterData) => Promise<void>
  refreshAuth: () => Promise<void>
  clearError: () => void
}

interface RegisterData {
  email: string
  password: string
  first_name?: string
  last_name?: string
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      token: null,
      refreshToken: null,
      isAuthenticated: false,
      isLoading: false,
      error: null,

      login: async (email: string, password: string) => {
        set({ isLoading: true, error: null })
        try {
          const response = await api.post('/users/token/', { email, password })
          const { access, refresh } = response.data
          
          // Set token for subsequent requests
          api.defaults.headers.common['Authorization'] = `Bearer ${access}`
          
          // Fetch user profile
          const profileResponse = await api.get('/users/profile/')
          
          set({
            token: access,
            refreshToken: refresh,
            user: profileResponse.data,
            isAuthenticated: true,
            isLoading: false,
          })
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Login failed',
          })
          throw error
        }
      },

      logout: () => {
        delete api.defaults.headers.common['Authorization']
        set({
          user: null,
          token: null,
          refreshToken: null,
          isAuthenticated: false,
        })
      },

      register: async (data: RegisterData) => {
        set({ isLoading: true, error: null })
        try {
          await api.post('/users/register/', data)
          // Auto-login after registration
          await get().login(data.email, data.password)
        } catch (error: any) {
          set({
            isLoading: false,
            error: error.response?.data?.detail || 'Registration failed',
          })
          throw error
        }
      },

      refreshAuth: async () => {
        const { refreshToken } = get()
        if (!refreshToken) {
          get().logout()
          return
        }

        try {
          const response = await api.post('/users/token/refresh/', {
            refresh: refreshToken,
          })
          const { access } = response.data
          
          api.defaults.headers.common['Authorization'] = `Bearer ${access}`
          set({ token: access })
        } catch {
          get().logout()
        }
      },

      clearError: () => set({ error: null }),
    }),
    {
      name: 'auth-storage',
      partialize: (state) => ({
        token: state.token,
        refreshToken: state.refreshToken,
        user: state.user,
        isAuthenticated: state.isAuthenticated,
      }),
    }
  )
)

// Set up auth header on app load
const token = useAuthStore.getState().token
if (token) {
  api.defaults.headers.common['Authorization'] = `Bearer ${token}`
}
