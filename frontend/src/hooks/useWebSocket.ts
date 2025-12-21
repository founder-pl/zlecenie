/**
 * Zlecenie.net - WebSocket Hook
 * =============================
 * 
 * Real-time notifications via WebSocket connection.
 */
import { useEffect, useRef, useCallback, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import toast from 'react-hot-toast'
import { useAuthStore } from '../stores/authStore'
import { orderKeys } from './useOrders'
import { offerKeys } from './useOffers'

// WebSocket message types
interface WSMessage {
  type: 'system' | 'notification' | 'offer' | 'message' | 'order_update' | 'escrow_event' | 'milestone' | 'error'
  event: string
  data: Record<string, any>
  timestamp: string
}

interface UseWebSocketOptions {
  autoConnect?: boolean
  reconnectAttempts?: number
  reconnectInterval?: number
  onMessage?: (message: WSMessage) => void
}

type ConnectionStatus = 'disconnected' | 'connecting' | 'connected' | 'error'

/**
 * WebSocket connection hook
 */
export function useWebSocket(options: UseWebSocketOptions = {}) {
  const {
    autoConnect = true,
    reconnectAttempts = 5,
    reconnectInterval = 3000,
    onMessage,
  } = options

  const { isAuthenticated } = useAuthStore()
  const queryClient = useQueryClient()
  
  const wsRef = useRef<WebSocket | null>(null)
  const reconnectCountRef = useRef(0)
  const reconnectTimeoutRef = useRef<NodeJS.Timeout>()
  
  const [status, setStatus] = useState<ConnectionStatus>('disconnected')
  const [lastMessage, setLastMessage] = useState<WSMessage | null>(null)

  // Get WebSocket URL
  const getWsUrl = useCallback(() => {
    const token = localStorage.getItem('access_token')
    if (!token) return null
    
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const host = import.meta.env.VITE_WS_URL || `${protocol}//${window.location.host}`
    return `${host}/api/v1/ws?token=${token}`
  }, [])

  // Handle incoming messages
  const handleMessage = useCallback((event: MessageEvent) => {
    try {
      const message: WSMessage = JSON.parse(event.data)
      setLastMessage(message)
      
      // Custom handler
      if (onMessage) {
        onMessage(message)
      }

      // Default handlers by type
      switch (message.type) {
        case 'offer':
          handleOfferEvent(message, queryClient)
          break
        case 'message':
          handleMessageEvent(message)
          break
        case 'order_update':
          handleOrderUpdateEvent(message, queryClient)
          break
        case 'escrow_event':
          handleEscrowEvent(message, queryClient)
          break
        case 'milestone':
          handleMilestoneEvent(message, queryClient)
          break
        case 'system':
          // Connection events, ignore
          break
        case 'error':
          console.error('WebSocket error:', message.data)
          break
      }
    } catch (error) {
      console.error('Failed to parse WebSocket message:', error)
    }
  }, [onMessage, queryClient])

  // Connect to WebSocket
  const connect = useCallback(() => {
    const url = getWsUrl()
    if (!url || wsRef.current?.readyState === WebSocket.OPEN) {
      return
    }

    setStatus('connecting')
    
    try {
      const ws = new WebSocket(url)
      
      ws.onopen = () => {
        setStatus('connected')
        reconnectCountRef.current = 0
        console.log('WebSocket connected')
      }
      
      ws.onmessage = handleMessage
      
      ws.onclose = (event) => {
        setStatus('disconnected')
        wsRef.current = null
        
        // Auto-reconnect if not intentional close
        if (event.code !== 1000 && reconnectCountRef.current < reconnectAttempts) {
          reconnectCountRef.current++
          reconnectTimeoutRef.current = setTimeout(() => {
            console.log(`WebSocket reconnecting (${reconnectCountRef.current}/${reconnectAttempts})...`)
            connect()
          }, reconnectInterval)
        }
      }
      
      ws.onerror = (error) => {
        setStatus('error')
        console.error('WebSocket error:', error)
      }
      
      wsRef.current = ws
    } catch (error) {
      setStatus('error')
      console.error('Failed to create WebSocket:', error)
    }
  }, [getWsUrl, handleMessage, reconnectAttempts, reconnectInterval])

  // Disconnect
  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current)
    }
    
    if (wsRef.current) {
      wsRef.current.close(1000, 'User disconnect')
      wsRef.current = null
    }
    
    setStatus('disconnected')
    reconnectCountRef.current = 0
  }, [])

  // Send message
  const send = useCallback((action: string, data: Record<string, any> = {}) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action, ...data }))
    }
  }, [])

  // Subscribe to order updates
  const subscribeToOrder = useCallback((orderId: string) => {
    send('subscribe', { order_id: orderId })
  }, [send])

  // Unsubscribe from order updates
  const unsubscribeFromOrder = useCallback((orderId: string) => {
    send('unsubscribe', { order_id: orderId })
  }, [send])

  // Auto-connect/disconnect based on auth
  useEffect(() => {
    if (autoConnect && isAuthenticated) {
      connect()
    } else {
      disconnect()
    }
    
    return () => {
      disconnect()
    }
  }, [autoConnect, isAuthenticated, connect, disconnect])

  return {
    status,
    lastMessage,
    connect,
    disconnect,
    send,
    subscribeToOrder,
    unsubscribeFromOrder,
    isConnected: status === 'connected',
  }
}

// ============================================
// Event Handlers
// ============================================

function handleOfferEvent(message: WSMessage, queryClient: any) {
  const { event, data } = message
  
  switch (event) {
    case 'new':
      toast.success(`Nowa oferta na zlecenie!`, {
        icon: '📩',
        duration: 5000,
      })
      // Invalidate offers query
      queryClient.invalidateQueries({ queryKey: offerKeys.forOrder(data.order_id) })
      queryClient.invalidateQueries({ queryKey: orderKeys.detail(data.order_id) })
      break
      
    case 'accepted':
      toast.success(`Twoja oferta została zaakceptowana! 🎉`, {
        duration: 8000,
      })
      queryClient.invalidateQueries({ queryKey: offerKeys.my() })
      break
      
    case 'rejected':
      toast(`Twoja oferta została odrzucona`, {
        icon: '😔',
      })
      queryClient.invalidateQueries({ queryKey: offerKeys.my() })
      break
  }
}

function handleMessageEvent(message: WSMessage) {
  const { data } = message
  
  toast(`Nowa wiadomość od ${data.message?.sender_name || 'użytkownika'}`, {
    icon: '💬',
    duration: 4000,
  })
}

function handleOrderUpdateEvent(message: WSMessage, queryClient: any) {
  const { event, data } = message
  
  switch (event) {
    case 'status_changed':
      toast(`Status zlecenia zmieniony na: ${data.status}`, {
        icon: '📋',
      })
      break
      
    case 'cancelled':
      toast.error(`Zlecenie zostało anulowane`)
      break
  }
  
  queryClient.invalidateQueries({ queryKey: orderKeys.detail(data.order_id) })
  queryClient.invalidateQueries({ queryKey: orderKeys.lists() })
}

function handleEscrowEvent(message: WSMessage, queryClient: any) {
  const { event, data } = message
  
  switch (event) {
    case 'funded':
      toast.success(`Wpłata ${data.amount} PLN została zaksięgowana`, {
        icon: '💰',
      })
      break
      
    case 'released':
      toast.success(`Środki ${data.amount} PLN zostały zwolnione!`, {
        icon: '🎉',
        duration: 8000,
      })
      break
      
    case 'refunded':
      toast(`Zwrot ${data.amount} PLN został zrealizowany`, {
        icon: '↩️',
      })
      break
  }
  
  queryClient.invalidateQueries({ queryKey: ['escrow', 'status', data.order_id] })
}

function handleMilestoneEvent(message: WSMessage, queryClient: any) {
  const { event, data } = message
  
  switch (event) {
    case 'submitted':
      toast.success(`Etap "${data.milestone?.title}" został zgłoszony do akceptacji`, {
        icon: '📤',
      })
      break
      
    case 'approved':
      toast.success(`Etap "${data.milestone?.title}" został zatwierdzony!`, {
        icon: '✅',
        duration: 6000,
      })
      break
      
    case 'revision_requested':
      toast(`Wymagane poprawki dla etapu "${data.milestone?.title}"`, {
        icon: '🔄',
      })
      break
  }
  
  queryClient.invalidateQueries({ queryKey: orderKeys.detail(data.order_id) })
}

// ============================================
// Convenience Hooks
// ============================================

/**
 * Hook to subscribe to a specific order's updates
 */
export function useOrderSubscription(orderId: string | undefined) {
  const { subscribeToOrder, unsubscribeFromOrder, isConnected } = useWebSocket()

  useEffect(() => {
    if (orderId && isConnected) {
      subscribeToOrder(orderId)
      
      return () => {
        unsubscribeFromOrder(orderId)
      }
    }
  }, [orderId, isConnected, subscribeToOrder, unsubscribeFromOrder])
}

/**
 * Connection status indicator component helper
 */
export function useConnectionStatus() {
  const { status } = useWebSocket({ autoConnect: true })
  
  const statusConfig = {
    disconnected: { color: 'gray', label: 'Rozłączono' },
    connecting: { color: 'yellow', label: 'Łączenie...' },
    connected: { color: 'green', label: 'Połączono' },
    error: { color: 'red', label: 'Błąd połączenia' },
  }
  
  return {
    status,
    ...statusConfig[status],
  }
}
