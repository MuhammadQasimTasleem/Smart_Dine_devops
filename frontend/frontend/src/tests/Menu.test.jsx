import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import Menu from '../pages/Menu';
import { CartProvider } from '../context/CartContext';
import * as menuService from '../services/menuService';

vi.mock('../services/menuService', () => ({
  fetchMenuItems: vi.fn(),
}));

const sampleItems = [
  {
    id: 101,
    name: 'Chicken Biryani',
    description: 'Aromatic basmati rice',
    price: 349,
    category: 'biryani',
    isVeg: false,
    rating: 4.8,
    image: 'https://example.com/biryani.jpg',
  },
  {
    id: 102,
    name: 'Masala Chai',
    description: 'Spiced Indian tea',
    price: 49,
    category: 'beverages',
    isVeg: true,
    rating: 4.4,
    image: 'https://example.com/chai.jpg',
  },
];

describe('Menu page', () => {
  beforeEach(() => {
    vi.mocked(menuService.fetchMenuItems).mockResolvedValue(sampleItems);
  });

  it('fetches and displays API menu items and filters by search query', async () => {
    render(
      <MemoryRouter>
        <CartProvider>
          <Menu />
        </CartProvider>
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Chicken Biryani')).toBeInTheDocument();
      expect(screen.getByText('Masala Chai')).toBeInTheDocument();
    });

    const searchInput = screen.getByPlaceholderText(/Search dishes/i);
    fireEvent.change(searchInput, { target: { value: 'biryani' } });

    expect(screen.getByText('Chicken Biryani')).toBeInTheDocument();
    expect(screen.queryByText('Masala Chai')).not.toBeInTheDocument();
    expect(screen.getByText('1 item found')).toBeInTheDocument();
  });
});
