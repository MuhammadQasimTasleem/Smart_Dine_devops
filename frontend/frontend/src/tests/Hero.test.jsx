import React from 'react';
import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import Hero from '../components/home/Hero';

describe('Hero component', () => {
  it('renders Smart Dine welcome heading and primary navigation links', () => {
    render(
      <MemoryRouter>
        <Hero />
      </MemoryRouter>
    );

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/Welcome to Smart Dine/i);
    expect(screen.getByRole('link', { name: /Order Now/i })).toHaveAttribute('href', '/menu');
    expect(screen.getByRole('link', { name: /Book a Table/i })).toHaveAttribute('href', '/book-table');
  });
});
