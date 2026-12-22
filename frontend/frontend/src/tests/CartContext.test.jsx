import React from 'react';
import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { CartProvider, useCart } from '../context/CartContext';

const wrapper = ({ children }) => <CartProvider>{children}</CartProvider>;

describe('CartContext', () => {
  it('adds, increments, updates, removes, and clears cart items with total calculation', () => {
    const { result } = renderHook(() => useCart(), { wrapper });
    const pizza = { id: 1, name: 'Margherita Pizza', price: 299 };
    const drink = { id: 2, name: 'Mango Lassi', price: 89 };

    act(() => {
      result.current.addToCart(pizza);
      result.current.addToCart(pizza);
      result.current.addToCart(drink);
    });

    expect(result.current.cartItems).toHaveLength(2);
    expect(result.current.getCartCount()).toBe(3);
    expect(result.current.getCartTotal()).toBe(299 * 2 + 89);

    act(() => result.current.updateQuantity(1, 1));
    expect(result.current.getCartTotal()).toBe(299 + 89);

    act(() => result.current.removeFromCart(2));
    expect(result.current.cartItems).toHaveLength(1);

    act(() => result.current.clearCart());
    expect(result.current.cartItems).toHaveLength(0);
    expect(result.current.getCartTotal()).toBe(0);
  });
});
