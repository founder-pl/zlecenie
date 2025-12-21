/**
 * Zlecenie.net - Categories Hooks
 * React Query hooks for categories API
 */
import { useQuery } from '@tanstack/react-query'
import { categoriesApi } from '../api/client'
import type { Category } from '../types'

// Query keys
export const categoryKeys = {
  all: ['categories'] as const,
  list: () => [...categoryKeys.all, 'list'] as const,
  detail: (slug: string) => [...categoryKeys.all, 'detail', slug] as const,
}

interface CategoriesResponse {
  categories: Category[]
  total: number
}

/**
 * Hook to fetch all categories
 */
export function useCategories() {
  return useQuery({
    queryKey: categoryKeys.list(),
    queryFn: async () => {
      const response = await categoriesApi.list()
      return response.data as CategoriesResponse
    },
    staleTime: 5 * 60 * 1000, // 5 minutes - categories rarely change
    gcTime: 30 * 60 * 1000, // 30 minutes cache
  })
}

/**
 * Hook to fetch single category by slug
 */
export function useCategory(slug: string) {
  return useQuery({
    queryKey: categoryKeys.detail(slug),
    queryFn: async () => {
      const response = await categoriesApi.get(slug)
      return response.data as Category
    },
    enabled: !!slug,
    staleTime: 5 * 60 * 1000,
  })
}

/**
 * Hook to get categories as select options
 */
export function useCategoryOptions() {
  const { data, isLoading } = useCategories()

  const options = data?.categories?.map(cat => ({
    value: cat.id,
    label: cat.name,
    slug: cat.slug,
    icon: cat.icon,
    color: cat.color,
  })) || []

  return {
    options,
    isLoading,
    getBySlug: (slug: string) => options.find(o => o.slug === slug),
    getById: (id: string) => options.find(o => o.value === id),
  }
}

/**
 * Hook to get popular categories (with most active orders)
 */
export function usePopularCategories(limit = 6) {
  const { data, isLoading } = useCategories()

  const popular = data?.categories
    ?.sort((a, b) => (b.active_orders || 0) - (a.active_orders || 0))
    .slice(0, limit) || []

  return {
    categories: popular,
    isLoading,
  }
}

/**
 * Hook for category tree (parent-children structure)
 */
export function useCategoryTree() {
  const { data, isLoading } = useCategories()

  // Build tree structure
  const tree = data?.categories?.reduce((acc, cat) => {
    if (!cat.parent_id) {
      // Root category
      acc.push({
        ...cat,
        children: data.categories.filter(c => c.parent_id === cat.id)
      })
    }
    return acc
  }, [] as (Category & { children: Category[] })[]) || []

  return {
    tree,
    isLoading,
    flatList: data?.categories || [],
  }
}
