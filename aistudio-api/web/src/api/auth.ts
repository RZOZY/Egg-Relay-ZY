import { request } from './client.ts'
import type { AuthCheckResponse, StatsResponse } from '@/types'

export interface RelayInfoResponse {
  configured_url: string
  suggested_url: string
  default_port: number
  local_online: boolean
}

export const authApi = {
  checkAuth(): Promise<AuthCheckResponse> {
    return request<AuthCheckResponse>('/auth/check')
  },

  getRelayInfo(): Promise<RelayInfoResponse> {
    return request<RelayInfoResponse>('/auth/relay-info')
  },

  verifyToken(token: string): Promise<StatsResponse> {
    return request<StatsResponse>('/stats', {
      headers: {
        Authorization: `Bearer ${token}`,
      },
    })
  },
}
