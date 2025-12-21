/**
 * Zlecenie.net - Orders Hooks
 * React Query hooks for orders API
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { ordersApi } from '../api/client'
import type { OrderFilters, CreateOrderData, Order, OrdersResponse, AIAnalysis } from '../types'
import toast from 'react-hot-toast'

// Query keys
export const orderKeys = {
  all: ['orders'] as const,
  lists: () => [...orderKeys.all, 'list'] as const,
  list: (filters: OrderFilters) => [...orderKeys.lists(), filters] as const,
  details: () => [...orderKeys.all, 'detail'] as const,
  detail: (id: string) => [...orderKeys.details(), id] as const,
  analysis: (id: string) => [...orderKeys.all, 'analysis', id] as const,
}

/**
 * Hook to fetch orders list with filters
 */
export function useOrders(filters: OrderFilters = {}) {
  return useQuery({
    queryKey: orderKeys.list(filters),
    queryFn: async () => {
      const response = await ordersApi.list(filters)
      return response.data as OrdersResponse
    },
    staleTime: 30 * 1000, // 30 seconds
    placeholderData: (previousData) => previousData,
  })
}

/**
 * Hook to fetch single order
 */
export function useOrder(id: string) {
  return useQuery({
    queryKey: orderKeys.detail(id),
    queryFn: async () => {
      const response = await ordersApi.get(id)
      return response.data as Order
    },
    enabled: !!id,
    staleTime: 60 * 1000, // 1 minute
  })
}

/**
 * Hook to fetch AI analysis for order
 */
export function useOrderAnalysis(id: string, enabled = true) {
  return useQuery({
    queryKey: orderKeys.analysis(id),
    queryFn: async () => {
      const response = await ordersApi.analyze(id)
      return response.data as AIAnalysis
    },
    enabled: enabled && !!id,
    staleTime: 5 * 60 * 1000, // 5 minutes
  })
}

/**
 * Hook to create order
 */
export function useCreateOrder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (data: CreateOrderData) => {
      const response = await ordersApi.create(data)
      return response.data as Order
    },
    onSuccess: (data) => {
      queryClient.invalidateQueries({ queryKey: orderKeys.lists() })
      toast.success('Zlecenie utworzone pomyślnie')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd tworzenia zlecenia')
    },
  })
}

/**
 * Hook to update order
 */
export function useUpdateOrder(id: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (data: Partial<CreateOrderData>) => {
      const response = await ordersApi.update(id, data)
      return response.data as Order
    },
    onSuccess: (data) => {
      queryClient.setQueryData(orderKeys.detail(id), data)
      queryClient.invalidateQueries({ queryKey: orderKeys.lists() })
      toast.success('Zlecenie zaktualizowane')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd aktualizacji')
    },
  })
}

/**
 * Hook to publish order
 */
export function usePublishOrder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (id: string) => {
      const response = await ordersApi.publish(id)
      return response.data as Order
    },
    onSuccess: (data, id) => {
      queryClient.setQueryData(orderKeys.detail(id), data)
      queryClient.invalidateQueries({ queryKey: orderKeys.lists() })
      toast.success('Zlecenie opublikowane!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd publikacji')
    },
  })
}

/**
 * Hook to cancel order
 */
export function useCancelOrder() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({ id, reason }: { id: string; reason?: string }) => {
      const response = await ordersApi.cancel(id, reason)
      return response.data
    },
    onSuccess: (_, { id }) => {
      queryClient.invalidateQueries({ queryKey: orderKeys.detail(id) })
      queryClient.invalidateQueries({ queryKey: orderKeys.lists() })
      toast.success('Zlecenie anulowane')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd anulowania')
    },
  })
}

/**
 * Hook for infinite scroll orders
 */
export function useInfiniteOrders(filters: Omit<OrderFilters, 'page'>) {
  return useQuery({
    queryKey: ['orders', 'infinite', filters],
    queryFn: async ({ pageParam = 1 }) => {
      const response = await ordersApi.list({ ...filters, page: pageParam })
      return response.data as OrdersResponse
    },
    // getNextPageParam: (lastPage) => {
    //   if (lastPage.page < lastPage.pages) {
    //     return lastPage.page + 1
    //   }
    //   return undefined
    // },
    staleTime: 30 * 1000,
  })
}

/**
 * Hook for search with debounce
 */
import { useState, useEffect } from 'react'

export function useOrderSearch(initialQuery = '', delay = 300) {
  const [query, setQuery] = useState(initialQuery)
  const [debouncedQuery, setDebouncedQuery] = useState(query)

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(query)
    }, delay)

    return () => clearTimeout(timer)
  }, [query, delay])

  const results = useOrders({
    search: debouncedQuery || undefined,
    per_page: 10,
  })

  return {
    query,
    setQuery,
    ...results,
  }
}
