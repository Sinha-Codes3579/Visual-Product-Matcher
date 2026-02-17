import React, { useState, useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { useDropzone } from 'react-dropzone';
import { toast, Toaster } from 'react-hot-toast';
import ProductCard from '../components/ProductCard';
import { searchByImage, getFilters, type FilterOptions, type SearchFilters, type Product } from '../services/api';

const HomePage: React.FC = () => {
  const [imageFile, setImageFile] = useState<File | null>(null);
  const [imageUrl, setImageUrl] = useState<string>('');
  const [preview, setPreview] = useState<string | null>(null);
  const [filters, setFilters] = useState<SearchFilters>({});
  const [filterOptions, setFilterOptions] = useState<FilterOptions>({
    categories: [],
    brands: [],
    colors: [],
    genders: [],
  });
  const [results, setResults] = useState<Product[]>([]);
  const [loading, setLoading] = useState<boolean>(false);
  const searchRef = useRef<HTMLDivElement>(null);
  
  // Load filters
  useEffect(() => {
    const loadFilters = async () => {
      try {
        const options = await getFilters();
        setFilterOptions(options);
      } catch (error) {
        console.error('Failed to load filters', error);
        toast.error('Failed to load filters');
      }
    };
    loadFilters();
  }, []);
  
  // Handle file drop
  const onDrop = (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (file) {
      setImageFile(file);
      setImageUrl('');
      setPreview(URL.createObjectURL(file));
    }
  };
  
  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'image/*': ['.jpeg', '.jpg', '.png', '.gif', '.webp']
    },
    maxFiles: 1,
  });
  
  // Handle search
  const handleSearch = async () => {
    if (!imageFile && !imageUrl) {
      toast.error('Please upload an image or enter a URL');
      return;
    }
    
    setLoading(true);
    
    try {
      const results = await searchByImage(imageFile, imageUrl || null, filters);
      setResults(results);
      
      if (results.length === 0) {
        toast('No similar products found. Try another image or different filters.');
      } else {
        toast.success(`Found ${results.length} similar products!`);
      }
    } catch (error) {
      console.error('Search failed', error);
      toast.error('Search failed. Please try again.');
    } finally {
      setLoading(false);
    }
  };
  
  return (
    <div className="min-h-screen bg-gray-50">
      <Toaster position="top-right" />
      
      {/* Hero Section */}
      <motion.section
        className="relative w-full h-[85vh] flex flex-col justify-center items-center text-center overflow-hidden"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ duration: 1.2 }}
      >
        {/* Background image with parallax effect coming from Project 1 */}
        <div 
          className="absolute inset-0 bg-cover bg-center z-0"
          style={{
            backgroundImage: "url('https://images.unsplash.com/photo-1521335629791-ce4aec67ddaf?auto=format&fit=crop&w=1600&q=80')",
          }}
        />
        
        <div className="absolute inset-0 bg-gradient-to-b from-black/60 via-black/40 to-black/70 z-0" />
        
        {/* Shimmer effect from Project 1 */}
        <motion.div
          className="absolute inset-0 bg-gradient-to-r from-transparent via-white/10 to-transparent z-10"
          animate={{ x: ['-100%', '100%'] }}
          transition={{ duration: 6, repeat: Infinity, ease: 'easeInOut' }}
        />
        
        <motion.div
          className="relative z-20 px-6 md:px-12 text-white"
          initial={{ y: 30, opacity: 0 }}
          animate={{ y: 0, opacity: 1 }}
          transition={{ duration: 1, delay: 0.5 }}
        >
          <h1 className="text-4xl md:text-6xl font-bold mb-6 drop-shadow-lg">
            Discover Your Style with AI Fashion 👗
          </h1>
          <p className="text-lg md:text-xl max-w-2xl mx-auto mb-8 text-gray-200">
            Upload or paste an image to instantly find visually similar fashion products.
          </p>
          <motion.button
            onClick={() => searchRef.current?.scrollIntoView({ behavior: 'smooth' })}
            className="bg-white text-black px-8 py-3 rounded-full text-lg font-semibold hover:bg-gray-200 transition shadow-lg"
            whileHover={{ scale: 1.08 }}
            whileTap={{ scale: 0.97 }}
          >
            🔍 Find Your Match
          </motion.button>
        </motion.div>
      </motion.section>
      
      {/* Search Section */}
      <div ref={searchRef} className="p-6 md:p-10">
        <div className="bg-white shadow-sm rounded-2xl px-6 py-4">
          <div className="flex flex-col md:flex-row gap-4">
            {/* Dropzone */}
            <div
              {...getRootProps()}
              className={`border-2 border-dashed rounded-lg p-4 w-full md:w-64 text-center cursor-pointer transition ${
                isDragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300'
              }`}
            >
              <input {...getInputProps()} />
              {preview ? (
                <img src={preview} alt="Preview" className="w-full h-32 object-cover rounded" />
              ) : (
                <div className="py-8">
                  <p className="text-gray-500">Drop image or click to upload</p>
                </div>
              )}
            </div>
            
            {/* URL Input */}
            <div className="flex-1">
              <input
                type="text"
                placeholder="Or paste image URL"
                value={imageUrl}
                onChange={(e) => {
                  setImageUrl(e.target.value);
                  setImageFile(null);
                  setPreview(e.target.value);
                }}
                className="w-full border border-gray-300 p-3 rounded-lg"
              />
            </div>
            
            {/* Search Button */}
            <button
              onClick={handleSearch}
              disabled={loading}
              className="bg-black text-white px-8 py-3 rounded-lg hover:bg-gray-800 transition disabled:opacity-50"
            >
              {loading ? 'Searching...' : 'Search'}
            </button>
          </div>
          
          {/* Filters */}
          <div className="flex flex-wrap gap-3 mt-4">
            <select
              className="border rounded-lg p-2"
              onChange={(e) => setFilters({ ...filters, category: e.target.value || undefined })}
              value={filters.category || ''}
            >
              <option value="">All Categories</option>
              {filterOptions.categories.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            
            <select
              className="border rounded-lg p-2"
              onChange={(e) => setFilters({ ...filters, brand: e.target.value || undefined })}
              value={filters.brand || ''}
            >
              <option value="">All Brands</option>
              {filterOptions.brands.map(b => (
                <option key={b} value={b}>{b}</option>
              ))}
            </select>
            
            <select
              className="border rounded-lg p-2"
              onChange={(e) => setFilters({ ...filters, color: e.target.value || undefined })}
              value={filters.color || ''}
            >
              <option value="">All Colors</option>
              {filterOptions.colors.map(c => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
            
            <select
              className="border rounded-lg p-2"
              onChange={(e) => setFilters({ ...filters, gender: e.target.value || undefined })}
              value={filters.gender || ''}
            >
              <option value="">All Genders</option>
              {filterOptions.genders.map(g => (
                <option key={g} value={g}>{g}</option>
              ))}
            </select>
            
            <input
              type="number"
              placeholder="Min Price"
              className="border rounded-lg p-2 w-24"
              onChange={(e) => setFilters({ ...filters, minPrice: e.target.value ? Number(e.target.value) : undefined })}
            />
            
            <input
              type="number"
              placeholder="Max Price"
              className="border rounded-lg p-2 w-24"
              onChange={(e) => setFilters({ ...filters, maxPrice: e.target.value ? Number(e.target.value) : undefined })}
            />
          </div>
        </div>
        
        {/* Results */}
        <div className="mt-8">
          {results.length > 0 ? (
            <>
              <h3 className="text-lg font-semibold text-gray-700 mb-4">
                {results.length} similar products found:
              </h3>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5 gap-4">
                {results.map((product) => (
                  <ProductCard key={product._id} product={product} />
                ))}
              </div>
            </>
          ) : (
            !loading && (
              <p className="text-gray-500 text-center mt-10">
                Upload or enter an image URL to find similar products.
              </p>
            )
          )}
        </div>
      </div>
    </div>
  );
};

export default HomePage;