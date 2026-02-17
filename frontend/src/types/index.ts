export interface Product {
  _id: string;
  name: string;
  category: string;
  brand?: string;
  color?: string;
  gender?: string;
  price: number;
  imageUrl: string;
  description?: string;
  similarity?: number;
  metadata?: {
    material?: string;
    sleeve?: string;
    fit?: string;
    pattern?: string;
    type?: string;
    [key: string]: any;
  };
  created_at?: string;
  updated_at?: string;
}

export interface FilterOptions {
  categories: string[];
  brands: string[];
  colors: string[];
  genders: string[];
}

export interface SearchFilters {
  category?: string;
  brand?: string;
  color?: string;
  gender?: string;
  minPrice?: number;
  maxPrice?: number;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
  error?: string;
}

export interface SearchResponse {
  results: Product[];
  message: string;
}