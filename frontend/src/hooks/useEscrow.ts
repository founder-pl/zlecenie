/**
 * Zlecenie.net - Escrow Hooks
 * React Query hooks for escrow/payments API
 */
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { escrowApi } from '../api/client'
import type { EscrowStatus } from '../types'
import toast from 'react-hot-toast'

// Query keys
export const escrowKeys = {
  all: ['escrow'] as const,
  status: (orderId: string) => [...escrowKeys.all, 'status', orderId] as const,
}

/**
 * Hook to fetch escrow status for an order
 */
export function useEscrowStatus(orderId: string) {
  return useQuery({
    queryKey: escrowKeys.status(orderId),
    queryFn: async () => {
      const response = await escrowApi.getStatus(orderId)
      return response.data as EscrowStatus
    },
    enabled: !!orderId,
    staleTime: 30 * 1000,
  })
}

/**
 * Hook to fund escrow
 */
export function useFundEscrow() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async ({
      orderId,
      amount,
      paymentMethod,
    }: {
      orderId: string
      amount: number
      paymentMethod: string
    }) => {
      const response = await escrowApi.fund(orderId, amount, paymentMethod)
      return response.data
    },
    onSuccess: (data, { orderId }) => {
      queryClient.invalidateQueries({ queryKey: escrowKeys.status(orderId) })
      // Return client_secret for Stripe payment
      return data
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd płatności')
    },
  })
}

/**
 * Hook to release milestone funds
 */
export function useReleaseMilestone() {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: async (milestoneId: string) => {
      const response = await escrowApi.releaseMilestone(milestoneId)
      return response.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: escrowKeys.all })
      toast.success('Środki zostały zwolnione!')
    },
    onError: (error: any) => {
      toast.error(error.response?.data?.detail || 'Błąd zwalniania środków')
    },
  })
}

/**
 * Hook for Stripe payment flow
 */
import { useState, useCallback } from 'react'
import { loadStripe } from '@stripe/stripe-js'

const stripePromise = loadStripe(import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY || '')

export function useStripePayment() {
  const [isProcessing, setIsProcessing] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const fundEscrow = useFundEscrow()

  const initiatePayment = useCallback(async (
    orderId: string,
    amount: number
  ) => {
    setIsProcessing(true)
    setError(null)

    try {
      // Create payment intent
      const result = await fundEscrow.mutateAsync({
        orderId,
        amount,
        paymentMethod: 'card',
      })

      const clientSecret = result.client_secret
      if (!clientSecret) {
        throw new Error('Brak client_secret z API')
      }

      // Load Stripe
      const stripe = await stripePromise
      if (!stripe) {
        throw new Error('Nie można załadować Stripe')
      }

      return {
        stripe,
        clientSecret,
      }
    } catch (err: any) {
      setError(err.message || 'Błąd inicjalizacji płatności')
      throw err
    } finally {
      setIsProcessing(false)
    }
  }, [fundEscrow])

  const confirmPayment = useCallback(async (
    stripe: any,
    clientSecret: string,
    paymentElement: any
  ) => {
    setIsProcessing(true)
    setError(null)

    try {
      const { error: stripeError, paymentIntent } = await stripe.confirmPayment({
        elements: paymentElement,
        confirmParams: {
          return_url: `${window.location.origin}/platnosc/sukces`,
        },
        redirect: 'if_required',
      })

      if (stripeError) {
        setError(stripeError.message || 'Błąd płatności')
        return { success: false, error: stripeError }
      }

      if (paymentIntent?.status === 'succeeded') {
        toast.success('Płatność zakończona sukcesem!')
        return { success: true, paymentIntent }
      }

      return { success: false, paymentIntent }
    } catch (err: any) {
      setError(err.message || 'Błąd potwierdzania płatności')
      return { success: false, error: err }
    } finally {
      setIsProcessing(false)
    }
  }, [])

  return {
    initiatePayment,
    confirmPayment,
    isProcessing,
    error,
    clearError: () => setError(null),
  }
}

/**
 * Calculate platform fee based on user type
 */
export function usePlatformFee(userType?: string) {
  const feeRates: Record<string, number> = {
    private: 0.12, // 12%
    business: 0.06, // 6%
    premium: 0.03, // 3%
  }

  const rate = feeRates[userType || 'private'] || 0.12

  const calculateFee = useCallback((amount: number) => {
    return amount * rate
  }, [rate])

  const calculateNet = useCallback((amount: number) => {
    return amount * (1 - rate)
  }, [rate])

  return {
    rate,
    percentage: rate * 100,
    calculateFee,
    calculateNet,
  }
}
