/* API models — mirrors the DRF serializers */

export type Tier = 'free' | 'premium' | 'pro';

export interface User {
  email: string;
  first_name?: string;
  last_name?: string;
  is_email_verified?: boolean;
}

export interface ArticleListItem {
  id: number;
  slug: string;
  title: string;
  excerpt: string;
  required_tier: Tier | null;
  view_count: number;
  published_at: string | null;
  author_name?: string;
  category_name?: string;
  category_names?: string[];
  featured_image?: string | null;
}

export interface ArticleDetail extends ArticleListItem {
  body: string;
  author?: { name?: string; user?: string } | null;
  /** Present when a free-tier user is reading a premium article as a preview */
  remaining_free_articles?: number;
}

/** 403 payload the API returns for locked articles */
export interface Paywall {
  title: string;
  required_tier: Tier;
  message?: string;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface Category {
  name: string;
  slug: string;
  article_count: number;
}

export interface Plan {
  id: number;
  name: string;
  slug?: string;
  tier: Tier;
  price: string | number;
  interval?: string;
  description?: string;
  features?: string[];
  lemon_squeezy_variant_id?: string;
}

export interface Subscription {
  status: string;
  current_period_end: string | null;
  cancel_at_period_end: boolean;
  plan_details: Plan;
}

export interface CurrentSubscription {
  has_active_subscription: boolean;
  subscription?: Subscription;
}

export interface Transaction {
  id: number;
  created_at: string;
  lemon_squeezy_order_id: string;
  amount: string;
  currency: string;
  status: string;
}

export interface AuthResponse {
  access: string;
  refresh: string;
  user: User;
}
