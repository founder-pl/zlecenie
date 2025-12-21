/**
 * Zlecenie.net - Hooks Index
 * Export all custom hooks
 */

// Auth
export { useAuth, useRequireAuth, useRequireUserType } from './useAuth'

// Orders
export {
  useOrders,
  useOrder,
  useOrderAnalysis,
  useCreateOrder,
  useUpdateOrder,
  usePublishOrder,
  useCancelOrder,
  useInfiniteOrders,
  useOrderSearch,
  orderKeys,
} from './useOrders'

// Offers
export {
  useOffersForOrder,
  useMyOffers,
  useCreateOffer,
  useAcceptOffer,
  useRejectOffer,
  useWithdrawOffer,
  useOfferForm,
  offerKeys,
} from './useOffers'

// Categories
export {
  useCategories,
  useCategory,
  useCategoryOptions,
  usePopularCategories,
  useCategoryTree,
  categoryKeys,
} from './useCategories'

// Escrow
export {
  useEscrowStatus,
  useFundEscrow,
  useReleaseMilestone,
  useStripePayment,
  usePlatformFee,
  escrowKeys,
} from './useEscrow'

// WebSocket (Real-time)
export {
  useWebSocket,
  useOrderSubscription,
  useConnectionStatus,
} from './useWebSocket'

// Utility hooks
export { useDebounce } from './useDebounce'
export { useLocalStorage } from './useLocalStorage'
export { useMediaQuery } from './useMediaQuery'
