import axios from 'axios';

const API_BASE = process.env.REACT_APP_API_URL || 'http://localhost:8000/api/v1';

export interface FilterOptions {
  categories: string[];
  brands: string[];
  colors: string[];
  genders: string[];
}

export interface Product {
  _id: string;
  name: string;
  category: string;
  brand?: string;
  color?: string;
  gender?: string;
  price: number;
  imageUrl: string;
  similarity?: number;
  metadata?: Record<string, any>;
}

export interface SearchFilters {
  category?: string | undefined;
  brand?: string | undefined;
  color?: string | undefined;
  gender?: string | undefined;
  minPrice?: number | undefined;
  maxPrice?: number | undefined;
}

const api = axios.create({
  baseURL: API_BASE,
  headers: {
    'Content-Type': 'multipart/form-data',
  },
});

export const getFilters = async (): Promise<FilterOptions> => {
  const response = await axios.get(`${API_BASE}/filters`);
  return response.data;
};

export const searchByImage = async (
  imageFile: File | null,
  imageUrl: string | null,
  filters: SearchFilters,
  topK: number = 10
): Promise<Product[]> => {
  const formData = new FormData();
  
  if (imageFile) {
    formData.append('image', imageFile);
  } else if (imageUrl) {
    formData.append('imageUrl', imageUrl);
  } else {
    throw new Error('No image provided');
  }
  
  // Add filters
  if (filters.category) formData.append('category', filters.category);
  if (filters.brand) formData.append('brand', filters.brand);
  if (filters.color) formData.append('color', filters.color);
  if (filters.gender) formData.append('gender', filters.gender);
  if (filters.minPrice) formData.append('minPrice', filters.minPrice.toString());
  if (filters.maxPrice) formData.append('maxPrice', filters.maxPrice.toString());
  
  formData.append('top_k', topK.toString());
  
  const response = await api.post('/match', formData);
  return response.data;
};

export const getProducts = async (
  skip: number = 0,
  limit: number = 50,
  category?: string,
  brand?: string
): Promise<Product[]> => {
  const params = new URLSearchParams();
  params.append('skip', skip.toString());
  params.append('limit', limit.toString());
  if (category) params.append('category', category);
  if (brand) params.append('brand', brand);
  
  const response = await axios.get(`${API_BASE}/products?${params.toString()}`);
  return response.data;
};

export const getProduct = async (id: string): Promise<Product> => {
  const response = await axios.get(`${API_BASE}/products/${id}`);
  return response.data;
};