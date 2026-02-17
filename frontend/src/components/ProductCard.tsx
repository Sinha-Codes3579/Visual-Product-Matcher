import React from 'react';

interface Product {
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

interface ProductCardProps {
  product: Product;
}

const ProductCard: React.FC<ProductCardProps> = ({ product }) => {
  const imageUrl = product.imageUrl || 'https://via.placeholder.com/300x400?text=No+Image';
  
  return (
    <div className="bg-white rounded-xl overflow-hidden shadow-md hover:shadow-lg transition-all duration-300 cursor-pointer group">
      <div className="w-full h-72 bg-gray-100 flex items-center justify-center overflow-hidden">
        <img
          src={imageUrl}
          alt={product.name}
          className="object-cover w-full h-full group-hover:scale-105 transition-transform duration-300"
          onError={(e) => {
            (e.target as HTMLImageElement).src = 'https://via.placeholder.com/300x400?text=Image+Unavailable';
          }}
        />
      </div>
      
      <div className="p-4 flex flex-col gap-1">
        <h3 className="font-semibold text-gray-800 truncate">{product.name}</h3>
        
        <p className="text-sm text-gray-500">
          {product.category} — {product.color || 'Unknown Color'}
        </p>
        
        <div className="flex justify-between items-center mt-2">
          <span className="text-lg font-bold text-gray-900">₹{product.price}</span>
          {product.brand && (
            <span className="text-sm text-gray-600 italic">{product.brand}</span>
          )}
        </div>
        
        {product.similarity && (
          <div className="text-xs text-gray-500 mt-1">
            🔍 Match Score: {(product.similarity * 100).toFixed(1)}%
          </div>
        )}
      </div>
    </div>
  );
};

export default ProductCard;