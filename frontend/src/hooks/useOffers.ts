/**
 * Zlecenie.net - Offers Hooks
 * React Query hooks for offers API
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { offersApi } from '../api/client'
import type { CreateOfferData, Offer, OffersResponse } from '../types'
import toast from 'react-hot-toast'

// Query keys
export const offerKeys = {
  all: ['offers'] as const,
  forOrder: (orderId: string) => [...offerKeys.all, 'order', orderId] as const,
  my: () => [...offerKeys.all, 'my'] as const,
  detail: (id: string) => [...offerKeys.all, 'detail', id] as const,
}

/**
 * Hook to fetch offers for an order
 */
export function useOffersForOrder(orderId: string) {
  return useQuery({
    queryKey: offerKeys.forOrder(orderId),
    queryFn: async () => {
      const response = await offersApi.listForOrder(orderId)
      return response.data as OffersResponse
    },
    enabled: !!orderId,
    staleTime: 30 * 1000,
  })
}

/**
 * Hook to fetch user's own offers
 */
export function useMyOffers() {
  return useQuery({
    queryKey: offerKeys.my(),
    queryFn: async () => {
      const response = await offersApi.listMy()
      return response.data as OffersResponse
    },
    staleTime: 30 * 1000,
  })
}

/**
 * Hook to create offer
 */
export function useCreateOffer(orderId: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (data: CreateOfferData) => {
      const response = await offersApi.create(orderId, data)
      return response.data as Offer
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: offerKeys.forOrder(orderId) })
      queryClient.invalidateQueries({ queryKey: offerKeys.my() })
      toast.success('Oferta złożona pomyślnie!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd składania oferty')
    },
  })
}

/**
 * Hook to accept offer
 */
export function useAcceptOffer() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (offerId: string) => {
      const response = await offersApi.accept(offerId)
      return response.data
    },
    onSuccess: (_, offerId) => {
      queryClient.invalidateQueries({ queryKey: offerKeys.all })
      toast.success('Oferta zaakceptowana!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd akceptacji oferty')
    },
  })
}

/**
 * Hook to reject offer
 */
export function useRejectOffer() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({ offerId, reason }: { offerId: string; reason?: string }) => {
      const response = await offersApi.reject(offerId, reason)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: offerKeys.all })
      toast.success('Oferta odrzucona')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd odrzucania oferty')
    },
  })
}

/**
 * Hook to withdraw offer
 */
export function useWithdrawOffer() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (offerId: string) => {
      const response = await offersApi.withdraw(offerId)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: offerKeys.all })
      toast.success('Oferta wycofana')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd wycofywania oferty')
    },
  })
}

/**
 * Hook for offer form state management
 */
import { useState, useCallback } from 'react'

export function useOfferForm(initialData?: Partial<CreateOfferData>) {
  const [formData, setFormData] = useState<CreateOfferData>({
    message: initialData?.message || '',
    proposed_price: initialData?.proposed_price || 0,
    price_type: initialData?.price_type || 'fixed',
    proposed_duration: initialData?.proposed_duration,
    proposed_deadline: initialData?.proposed_deadline,
  })

  const updateField = useCallback(<K extends keyof CreateOfferData>(
    field: K,
    value: CreateOfferData[K]
  ) => {
    setFormData(prev => ({ ...prev, [field]: value }))
  }, [])

  const reset = useCallback(() => {
    setFormData({
      message: '',
      proposed_price: 0,
      price_type: 'fixed',
    })
  }, [])

  const isValid = formData.message.length >= 50 && formData.proposed_price > 0

  return {
    formData,
    updateField,
    reset,
    isValid,
  }
}
